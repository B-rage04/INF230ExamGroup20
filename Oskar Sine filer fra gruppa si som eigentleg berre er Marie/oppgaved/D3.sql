use `worksheet-d`;

-- Group 12
-- Marie Kjelbergnes, Sara Haddad, Anne Aamodt, Oskar Nerheim

-- Aims to store the exactly same information as in worksheet C

insert into person (user_id, user_role, person_name) VALUES 
    (1, "quality reviewer", "Jerry Lund"),
    (2, "developer", "Kiara Hansen"),
    (3, "user", "Tom Berg");

insert into compute_node(compute_node_id, hostname, operating_system, compute_node_label) values
    (1, "kiara-laptop", "Linux Fedora 42", "Kiara's compute node"),
    (2, "tom-laptop", "Windows 11", "Tom's compute node");

insert into external_dataset (dataset_uri, dataset_identifier) values
    ("http://example.org/external_dataset", "DS-0001");

insert into numeric_result(numeric_result_id, numerical_unit, scalar_value, created_at) values
    (1, "Newton", 199.0, "2024-01-15 12:00:00"),
    (2, "Newton", 180000.0, "2024-02-15 12:00:00");

insert into simulation_model(model_uri, model_name, model_abstract, developed_by) values
    ("http://example.org/Kiaras_model", "Car crash model", "Simulating forces on a car in a crash", 2);

insert into simulation_run(run_uri_id, responsible_user_id, model_uri, dataset_uri, numeric_result_id, compute_node_id, reproduces_uri_id, run_type, date_performed) values
    ("http://example.org/kiara_run", 2, "http://example.org/Kiaras_model", "http://example.org/external_dataset", 1, 1, null, "original", "2024-01-15 10:30:00"),
    ("http://example.org/tom_run", 3, "http://example.org/Kiaras_model", "http://example.org/external_dataset", 2, 2, "http://example.org/kiara_run", "reproduction", "2024-02-15 10:30:00");

insert into reproduction_assessment(assessment_id, responsible_user_id, original_run_uri_id, reproduction_run_uri_id, successfully_reproduced, date_conducted) values
    (1, 1, "http://example.org/kiara_run", "http://example.org/tom_run", false, "2024-03-15 10:30:00")