use `worksheet-d`;

-- Group 12
-- Marie Kjelbergnes, Sara Haddad, Anne Aamodt, Oskar Nerheim

create table compute_node(
    compute_node_id int,

    hostname varchar(255),
    operating_system varchar(255),
    compute_node_label varchar(511),

    primary key(compute_node_id)
);

-- role is a reserved keyword, therefore, we use user_role, not role
-- so is name apparently??
create table person(
    user_id int,

    user_role varchar(32), 
    person_name varchar(511),

    primary key(user_id)
);

create table numeric_result(
    numeric_result_id int,

    numerical_unit varchar(32),
    scalar_value float(53),
    created_at timestamp,

    primary key(numeric_result_id)
);

create table simulation_model(
    model_uri varchar(511),

    developed_by int,

    model_name varchar(64),
    model_abstract varchar(511),

    primary key(model_uri),

    foreign key(developed_by) references person(user_id)
);

create table external_dataset(
    dataset_uri varchar(511),

    dataset_identifier varchar(255),

    primary key(dataset_uri)
);

create table simulation_run(
    run_uri_id varchar(511),

    responsible_user_id int, -- foreign
    model_uri varchar(511),
    dataset_uri varchar(511),
    numeric_result_id int,
    compute_node_id int,
    reproduces_uri_id varchar(511),

    run_type varchar(32),
    date_performed timestamp,

    primary key(run_uri_id),

    foreign key(responsible_user_id) references person(user_id),
    foreign key(model_uri) references simulation_model(model_uri),
    foreign key(dataset_uri) references external_dataset(dataset_uri),
    foreign key(numeric_result_id) references numeric_result(numeric_result_id),
    foreign key(compute_node_id) references compute_node(compute_node_id),

    foreign key(reproduces_uri_id) references simulation_run(run_uri_id)
);

create table reproduction_assessment(
    assessment_id int,

    responsible_user_id int, -- foreign
    original_run_uri_id varchar(511),
    reproduction_run_uri_id varchar(511),

    successfully_reproduced boolean,
    date_conducted timestamp,

    primary key(assessment_id),

    foreign key(responsible_user_id) references person(user_id),
    foreign key(original_run_uri_id) references simulation_run(run_uri_id),
    foreign key(reproduction_run_uri_id) references simulation_run(run_uri_id)
);