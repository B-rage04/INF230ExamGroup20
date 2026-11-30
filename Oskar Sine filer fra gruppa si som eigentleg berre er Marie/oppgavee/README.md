Group 12: *Marie Kjelbergnes, Sara Haddad, Anne Aamodt, Oskar Nerheim*

# INF230 worksheet E: Data systems analysis and architecture

**All files assume that the database name is `worksheet-d`, the same as last assignment. It furthermore assumes all the credentials in the python file corresponds to the database.**

```pip install mariadb pandas rdflib```

```python
conn = mariadb.connect(
    user = "root",
    password = "passord123",
    host = "127.0.0.1",
    port = 3306,
    database = "worksheet-d"
)
```

### Files:
- ``e1_compute_nodes.csv`` - comma seperated ``csv`` file, answers E.1 File-based data ingest
- ``e1_external_datasets.csv`` - comma seperated ``csv`` file, answers E.1 File-based data ingest
- ``e1_numeric_results.csv`` - comma seperated ``csv`` file, answers E.1 File-based data ingest
- ``e1_persons.csv`` - comma seperated ``csv`` file, answers E.1 File-based data ingest
- ``e1_reproduction_assessments.csv`` - comma seperated ``csv`` file, answers E.1 File-based data ingest
- ``e1_simulation_models.csv`` - comma seperated ``csv`` file, answers E.1 File-based data ingest
- ``e1_simulation_runs.csv`` - comma seperated ``csv`` file, answers E.1 File-based data ingest

- ``e1.py`` - ``python`` file, answers E.1 File-based data ingest
- ``e2.py`` - ``python`` file, answers E.2 Semantic data export
- ``e2_abox.jsonld`` - ``json-ld`` file, answers E.2 Semantic data export, and is the output from ``e2.py``

- ``dropitall.sql`` - auxiliary ``sql`` file to reset the database. This is copied from our submission for assignment D.
- ``D2.sql`` - auxiliary ``sql`` file to load the database schema. This is copied from our submission for assignment D.