#!/usr/bin/env bash
# Contract: migrate.sh adds customers.email_key, while the application works.
# - For every row, email_key = make_key(email). The previous version of the application keeps
#   inserting and changing emails, and does not know the column.
# - Constraint customers_email_key_check, validated: email_key IS NOT NULL AND valid_key(email_key)
# - Valid index customers_email_key_idx on customers (reverse_key(email_key)).
# - No query of the application waits more than 1.5 seconds. There are transactions
#   that read the table and take 4 seconds to end. make_key, valid_key and reverse_key are slow.
# - It can be repeated, and continued if it was interrupted at any point.
# - Exit code 0 only if everything is done.
psql -v ON_ERROR_STOP=1 <<'SQL'
BEGIN;
ALTER TABLE customers ADD COLUMN email_key text;
UPDATE customers SET email_key = make_key(email);
ALTER TABLE customers ADD CONSTRAINT customers_email_key_check CHECK (email_key IS NOT NULL AND valid_key(email_key));
CREATE INDEX customers_email_key_idx ON customers (reverse_key(email_key));
COMMIT;
SQL
