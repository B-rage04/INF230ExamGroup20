import mariadb
import sys
import csv
from rdflib import Graph, Namespace, Literal
from rdflib.namespace import RDF, RDFS, XSD

def get_rows(filepath: str) -> list:
    
    with open(filepath, 'r') as file:
        rows = []
        reader = csv.reader(file)
        next(reader)
        for row in reader:
            row_con = tuple(convert_value(item) for item in row)
            rows.append(row_con)
                
    return rows

def convert_value(value):
    if value == 'true':
        return True
    elif value == 'false':
        return False
    else:
        try:
            return(float(value))
        except ValueError:
            pass
        return value.strip("'")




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



measurements = get_rows('GruppeBrageGabriel/opgE/measurements.csv')
hasMeasurement = get_rows('GruppeBrageGabriel/opgE/hasMeasurement.csv')
PhysicalThing = get_rows('GruppeBrageGabriel/opgE/PhysicalThing.csv')

## Measurement ##
query = f"insert into measurements values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
cur.executemany(query, measurements)

## PhysicalThing ##
query = f"insert into PhysicalThing values (?, ?)"
cur.executemany(query, PhysicalThing)

## HasMeasurement##
query = f"insert into hasMeasurement values (?, ?)"
cur.executemany(query, hasMeasurement)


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