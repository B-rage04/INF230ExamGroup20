import mariadb
import sys
from rdflib import Graph, Namespace, Literal
from rdflib.namespace import RDF, RDFS, XSD

def get_rows(filepath: str) -> list:
    """
    Processes a CSV file and returns a list of strings
    where the strings are the rows of the CSV file
    given in a SQL friendly syntax for\n
    INSERT INTO *table* VALUES *row*

    :param filepath: String of the relative path of the CSV file
    """
    rows = []  # List of SQL friendly value strings
    with open(filepath, 'r') as file:
        file.readline()  # Header
        lines = file.readlines()
        # Goes through each line in the CSV file
        # Builds a string of each line in the format
        # (val1, val2, val3, ..., valn)
        for line in lines:
            line = line.strip().split(',')
            row = "("
            for item in line[:-1]:
                row += f'{item}, '
            row += f'{line[-1]})'
            rows.append(row)
    return rows


try:
    conn = mariadb.connect(
        user="g20E",
        password="g20E",
        host="localhost",
        port=3306,
        database="g20E"
    )
    print("Connected to database")

except mariadb.Error as e:
    print(f"Error: {e}")
    sys.exit(1)

cur = conn.cursor()

cur.execute("SELECT VERSION()")
print(cur.fetchone())


print("------------------------------------------------ Getting rows ------------------------------------------------")
measurements = get_rows('GruppeBrageGabriel/opgE/measurements.csv')
hasMeasurement = get_rows('GruppeBrageGabriel/opgE/hasMeasurement.csv')
PhysicalThing = get_rows('GruppeBrageGabriel/opgE/PhysicalThing.csv')

print("--------------------------------------------- Measurements ---------------------------------------------")
for row in measurements:
    cur.execute(f"insert into measurements values {row};")
    print(f"Inserted {row} into measurements")

print("--------------------------------------------- PhysicalThing ---------------------------------------------")
for row in PhysicalThing:
    cur.execute(f"insert into PhysicalThing values {row};")
    print(f"Inserted {row} into PhysicalThing")

print("--------------------------------------------- hasMeasurement ---------------------------------------------")
for row in hasMeasurement:
    cur.execute(f"insert into hasMeasurement values {row};")
    print(f"Inserted {row} into hasMeasurement")


conn.commit()


# Retrieve SQL data
cur.execute("SELECT * FROM measurements")
measurements = cur.fetchall()

cur.execute("SELECT * FROM PhysicalThing")
physical_things = cur.fetchall()

cur.execute("SELECT * FROM hasMeasurement")
relationships = cur.fetchall()

# Create RDF graph and namespaces
g = Graph()

TP = Namespace("https://home.bawue.de/~horsch/teaching/inf230/lab/skriftleg-levering.html#")
g.bind("tp", TP)

DATA = Namespace("https://home.bawue.de/~horsch/teaching/inf230/lab/data#")
g.bind("data", DATA)


# Create PhysicalThing instances
for row in physical_things:
    physical_thing_id = row[0]
    thing_title = row[1]

    thing = DATA[f"PhysicalThing{physical_thing_id}"]

    # Class
    g.add((thing, RDF.type, TP.PhysicalThing))

    # Name
    g.add((
        thing,
        TP.Name,
        Literal(thing_title, datatype=XSD.string)
    ))

    # label
    g.add((
        thing,
        RDFS.label,
        Literal(thing_title)
    ))



# SQL column index -> ontology class
measurement_types = {
    6: TP.Length,
    7: TP.Mass,
    8: TP.Time,
    9: TP.ElectricCurrent,
    10: TP.Temperature,
    11: TP.AmountOfSubstance
}

# Create Measurement instances
for row in measurements:
    measurement_id = row[0]
    measurement_title = row[1]

    measurement = DATA[f"Measurement{measurement_id}"]

    # Every measurement is a Measurement
    g.add((measurement, RDF.type, TP.Measurement))

    # Measurement title
    g.add((
        measurement,
        RDFS.label,
        Literal(measurement_title)
    ))

    # MeasuredValue
    g.add((
        measurement,
        TP.MeasuredValue,
        Literal(row[2], datatype=XSD.float)
    ))

    # UncertaintyAbsolute
    g.add((
        measurement,
        TP.UncertaintyAbsolute,
        Literal(row[3], datatype=XSD.float)
    ))

    # ErrorAbsolute
    g.add((
        measurement,
        TP.ErrorAbsolute,
        Literal(row[4], datatype=XSD.float)
    ))

    # Add SIMeasurement superclass if applicable
    if row[5]:
        g.add((measurement, RDF.type, TP.SIMeasurement))

    # Determine specific measurement class
    for column, measurement_class in measurement_types.items():

        if row[column]:
            g.add((
                measurement,
                RDF.type,
                measurement_class
            ))


# Create relationships
for row in relationships:
    measurement_id = row[0]
    physical_thing_id = row[1]

    measurement = DATA[f"Measurement{measurement_id}"]
    thing = DATA[f"PhysicalThing{physical_thing_id}"]

    # PhysicalThing has a measurement
    g.add((
        thing,
        TP.HasMeasurement,
        measurement
    ))

    # Measurement belongs to a physical thing
    g.add((
        measurement,
        TP.MeasurementOf,
        thing
    ))

# Export JSON-LD
g.serialize(
    destination="FinalSubmission/output.jsonld",
    format="json-ld",
    auto_compact=True
)

conn.close()