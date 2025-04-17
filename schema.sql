CREATE TABLE IF NOT EXISTS reset_dates (
    db_backup DATE DEFAULT CURRENT_DATE
    );


CREATE TABLE IF NOT EXISTS ticket_types (
    type_id SERIAL NOT NULL,
    type_name TEXT NOT NULL,

    PRIMARY KEY (type_id)
    );


CREATE TABLE IF NOT EXISTS transaction_types (
    type_id SERIAL NOT NULL,
    type_name TEXT NOT NULL,

    PRIMARY KEY (type_id)
    );


CREATE TABLE IF NOT EXISTS payment_invoices (
    invoice_id SERIAL NOT NULL,
    bot_id BIGINT NOT NULL,

    PRIMARY KEY (invoice_id),
    FOREIGN KEY (bot_id)
        REFERENCES clients_bots (bot_id)
        ON DELETE CASCADE
    );


CREATE TABLE IF NOT EXISTS tickets (
    member_id BIGINT NOT NULL,
    thread_id BIGINT NOT NULL,
    ticket_type_id BIGINT NOT NULL,
    view_id SERIAL NOT NULL,

    PRIMARY KEY (member_id, thread_id),
    FOREIGN KEY (ticket_type_id)
        REFERENCES ticket_types(type_id)
        ON DELETE CASCADE
    );


CREATE TABLE IF NOT EXISTS payment_plans (
    plan_id SERIAL NOT NULL,
    plan_type TEXT NOT NULL,
    plan_fees NUMERIC(8, 2) NOT NULL,
    plan_months SMALLINT NOT NULL,

    PRIMARY KEY (plan_id)
    );


CREATE TABLE IF NOT EXISTS clients_bots (
    bot_id SERIAL NOT NULL,
    bot_name TEXT NOT NULL,
    bot_user_id BIGINT NULL,
    client_user_id BIGINT NOT NULL,
    payment_date DATE NOT NULL,
    payment_plan_id BIGINT NOT NULL,
    archival_date DATE GENERATED ALWAYS AS (payment_date + 1) STORED,
    is_archived BOOLEAN DEFAULT FALSE,

    PRIMARY KEY (bot_id),
    FOREIGN KEY (payment_plan_id)
        REFERENCES payment_plans (plan_id)
        ON DELETE CASCADE
    );


CREATE TABLE IF NOT EXISTS bot_transactions (
    transaction_id SERIAL NOT NULL,
    bot_id BIGINT NOT NULL,
    transaction_author_id BIGINT NOT NULL,
    transaction_type_id BIGINT NOT NULL,
    transaction_date DATE NOT NULL,
    transaction_amount NUMERIC(8, 2) NOT NULL,
    transaction_url TEXT NOT NULL,
    transaction_note TEXT NULL,

    PRIMARY KEY (transaction_id),
    FOREIGN KEY (bot_id)
        REFERENCES clients_bots (bot_id)
        ON DELETE CASCADE,
    FOREIGN KEY (transaction_type_id)
        REFERENCES transaction_types (type_id)
        ON DELETE CASCADE
    );
