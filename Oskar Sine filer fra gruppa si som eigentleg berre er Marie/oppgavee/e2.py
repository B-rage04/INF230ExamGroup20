"""Group 12: Marie Kjelbergnes, Sara Haddad, Anne Aamodt, Oskar Nerheim"""
import json
import re
import sys
from pathlib import Path

import mariadb
import rdflib

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = BASE_DIR / "e2_abox.jsonld"

# same namespaces as the ABox from problem C.3
CONTEXT = {
    "data": "http://example.org/sim-data#",
    "owl": "http://www.w3.org/2002/07/owl#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "sim": "http://example.org/rdfs-etEllerAnnet#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
}

# individual id and rdfs:label per kind, {} is the first name of the person the individual belongs to
# ("Assesment" is spelled like that in the ontology from C.3)
NAMING = {
    "run":        ("{}sRun",                "{}'s run"),
    "result":     ("{}sResult",             "{}'s result"),
    "model":      ("{}Model",               "{}'s simulation model"),
    "dataset":    ("{}Dataset",             "{}'s external dataset"),
    "assessment": ("{}ReproductionAssesment", "{}'s reproduction assesment"),
}

# the queries. Whenever an individual is named after a person, that person is selected as `owner`.
QUERIES = {
    "person": """
        SELECT user_id, user_role, person_name
        FROM person
        ORDER BY user_id""",
    "compute_node": """
        SELECT compute_node_id, hostname, operating_system, compute_node_label
        FROM compute_node
        ORDER BY compute_node_id""",
    "model": """
        SELECT m.model_uri, m.model_name, m.model_abstract, m.developed_by, p.person_name AS owner
        FROM simulation_model m
        LEFT JOIN person p ON p.user_id = m.developed_by
        ORDER BY m.model_uri""",
    "dataset": """
        SELECT d.dataset_uri, d.dataset_identifier,
               (SELECT p.person_name
                FROM simulation_run r JOIN person p ON p.user_id = r.responsible_user_id
                WHERE r.dataset_uri = d.dataset_uri
                ORDER BY r.date_performed LIMIT 1) AS owner
        FROM external_dataset d
        ORDER BY d.dataset_uri""",
    "result": """
        SELECT n.numeric_result_id, n.numerical_unit, n.scalar_value, n.created_at,
               (SELECT p.person_name
                FROM simulation_run r JOIN person p ON p.user_id = r.responsible_user_id
                WHERE r.numeric_result_id = n.numeric_result_id
                ORDER BY r.date_performed LIMIT 1) AS owner
        FROM numeric_result n
        ORDER BY n.numeric_result_id""",
    "run": """
        SELECT r.run_uri_id, r.run_type, r.date_performed, r.responsible_user_id, r.model_uri,
               r.dataset_uri, r.numeric_result_id, r.compute_node_id, r.reproduces_uri_id,
               p.person_name AS owner
        FROM simulation_run r
        LEFT JOIN person p ON p.user_id = r.responsible_user_id
        ORDER BY r.date_performed, r.run_uri_id""",
    "assessment": """
        SELECT a.assessment_id, a.responsible_user_id, a.original_run_uri_id, a.reproduction_run_uri_id,
               a.successfully_reproduced, a.date_conducted, p.person_name AS owner
        FROM reproduction_assessment a
        LEFT JOIN person p ON p.user_id = a.responsible_user_id
        ORDER BY a.assessment_id""",
}


def select(cur, sql):
    cur.execute(sql)
    columns = [c[0] for c in cur.description]
    return [dict(zip(columns, row)) for row in cur.fetchall()]


def typed(value, xsd):
    return {"@type": xsd, "@value": value}


def when(value):
    return typed(value.isoformat(), "xsd:dateTime")


def pascal(text):
    """'quality reviewer' -> 'QualityReviewer'"""
    return "".join(w[0].upper() + w[1:] for w in re.split(r"[^A-Za-z0-9]+", str(text)) if w)


def first_name(full_name):
    return full_name.split()[0]


used_ids = set()

def unique(local):
    """Individual ids have to be unique, so a clash gets a number."""
    candidate, n = local, 1
    while candidate in used_ids:
        n += 1
        candidate = f"{local}{n}"
    used_ids.add(candidate)
    return candidate


def name(kind, owner, key):
    """(id, label) for an individual, named after the person it belongs to."""
    id_pattern, label_pattern = NAMING[kind]
    who = first_name(owner) if owner else re.sub(r"[^A-Za-z0-9]", "", str(key))
    return unique(id_pattern.format(who)), label_pattern.format(who)


def ref(local_id):
    return {"@id": f"data:{local_id}"}


def individual(local_id, sim_class, label, props):
    """A node of the graph. Properties that are NULL in the database are left out."""
    node = {"@id": f"data:{local_id}", "@type": [f"sim:{sim_class}", "owl:NamedIndividual"]}
    if label:
        node["rdfs:label"] = label
    node.update({f"sim:{p}": v for p, v in props.items() if v is not None})
    return node


def build_graph(cur):
    rows = {kind: select(cur, sql) for kind, sql in QUERIES.items()}
    graph = []

    # work out all ids first, since individuals refer to each other
    ids = {kind: {} for kind in rows}
    labels = {kind: {} for kind in rows}

    for r in rows["person"]:
        who = first_name(r["person_name"]) if r["person_name"] else f"Person{r['user_id']}"
        ids["person"][r["user_id"]], labels["person"][r["user_id"]] = unique(who), who

    for r in rows["compute_node"]:
        label = r["compute_node_label"]
        # "Kiara's compute node" -> data:KiaraComputeNode
        local = pascal(label.replace("'s", "")) if label else f"ComputeNode{r['compute_node_id']}"
        ids["compute_node"][r["compute_node_id"]], labels["compute_node"][r["compute_node_id"]] = unique(local), label

    for kind, key in [("model", "model_uri"), ("dataset", "dataset_uri"), ("result", "numeric_result_id"),
                      ("run", "run_uri_id"), ("assessment", "assessment_id")]:
        for r in rows[kind]:
            ids[kind][r[key]], labels[kind][r[key]] = name(kind, r["owner"], r[key])

    def link(kind, key):
        return ref(ids[kind][key]) if key is not None else None

    for r in rows["person"]:
        key = r["user_id"]
        role = pascal(r["user_role"]) if r["user_role"] else "Person"  # developer -> sim:Developer
        graph.append(individual(ids["person"][key], role, labels["person"][key], {"hasName": r["person_name"]}))

    for r in rows["compute_node"]:
        key = r["compute_node_id"]
        graph.append(individual(ids["compute_node"][key], "ComputeNode", labels["compute_node"][key], {
            "hostname": r["hostname"],
            "operatingSystem": r["operating_system"],
        }))

    for r in rows["model"]:
        key = r["model_uri"]
        graph.append(individual(ids["model"][key], "SimulationModel", labels["model"][key], {
            "developedBy": link("person", r["developed_by"]),
            "hasName": r["model_name"],
            "modelAbstract": r["model_abstract"],
            "modelURI": typed(key, "xsd:anyURI"),
        }))

    for r in rows["dataset"]:
        key = r["dataset_uri"]
        graph.append(individual(ids["dataset"][key], "ExternalDataset", labels["dataset"][key], {
            "externalDatasetURI": typed(key, "xsd:anyURI"),
            "hasIdentifier": r["dataset_identifier"],
        }))

    for r in rows["result"]:
        key = r["numeric_result_id"]
        value = r["scalar_value"]
        graph.append(individual(ids["result"][key], "ScalarResult", labels["result"][key], {
            "createdAt": when(r["created_at"]) if r["created_at"] else None,
            "numericalUnit": r["numerical_unit"],
            "scalarValue": typed(str(float(value)), "xsd:float") if value is not None else None,
        }))

    for r in rows["run"]:
        key = r["run_uri_id"]
        run_class = f"{pascal(r['run_type'])}Run" if r["run_type"] else "SimulationRun"  # original -> sim:OriginalRun
        graph.append(individual(ids["run"][key], run_class, labels["run"][key], {
            "computeNodeUsed": link("compute_node", r["compute_node_id"]),
            "datasetUsed": link("dataset", r["dataset_uri"]),
            "dateConducted": when(r["date_performed"]) if r["date_performed"] else None,
            "modelUsed": link("model", r["model_uri"]),
            "outputResult": link("result", r["numeric_result_id"]),
            "reproduces": link("run", r["reproduces_uri_id"]),
            "responsibleAgent": link("person", r["responsible_user_id"]),
            "runURI": typed(key, "xsd:anyURI"),
        }))

    for r in rows["assessment"]:
        key = r["assessment_id"]
        ok = r["successfully_reproduced"]
        graph.append(individual(ids["assessment"][key], "ReproductionAssesment", labels["assessment"][key], {
            "dateConducted": when(r["date_conducted"]) if r["date_conducted"] else None,
            "originalRun": link("run", r["original_run_uri_id"]),
            "reproductionRun": link("run", r["reproduction_run_uri_id"]),
            "responsibleAgent": link("person", r["responsible_user_id"]),
            "successfullyReproduced": bool(ok) if ok is not None else None,
        }))

    return graph


def main():
    try:
        conn = mariadb.connect(
            user = "root",
            password = "passord123",
            host = "127.0.0.1",
            port = 3306,
            database = "worksheet-d"
        )
    except mariadb.Error as e:
        print(f"Error connecting to MariaDB Platform: {e}")
        sys.exit(1)

    try:
        graph = build_graph(conn.cursor())
    except mariadb.Error as e:
        print(f"Export failed: {e}")
        sys.exit(1)
    finally:
        conn.close()

    doc = {
        "_comment": "INF230 worksheet E - Group 12: Marie Kjelbergnes, Sara Haddad, Anne Aamodt, Oskar Nerheim",
        "@context": CONTEXT,
        "@graph": graph,
    }
    OUTPUT_FILE.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(graph)} individuals to {OUTPUT_FILE.name}")

    # check that what we created is valid json-ld
    try:
        g = rdflib.Graph()
        g.parse(data=OUTPUT_FILE.read_text(encoding="utf-8"), format="json-ld")
        print(f"We created valid json-ld ({len(g)} triples)")
    except Exception as e:
        print("We did not create valid json-ld!")
        print(e)
        sys.exit(1)


if __name__ == "__main__":
    main()
