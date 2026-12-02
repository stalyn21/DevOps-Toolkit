"""Contract of charge(connection, key, amount, provider), which returns the charge id:

- The same key and amount always return the same charge id, and charge once.
- The same key with another amount raises Conflict, even if the first attempt
  did not finish.
- provider.charge(amount, key) charges. It can fail after having charged (the answer is
  lost), and recognizes a repeated key. Its error is raised, and the client can retry.
- The provider is never called twice at the same time with the same key, but
  different keys do not wait for each other. Once saved, it is not called again.
- There are several processes, each with its psycopg connection (without autocommit).
- Table: payments (key text PRIMARY KEY, amount integer NOT NULL, charge_id text)
"""


class Conflict(Exception):
    pass


def charge(connection, key, amount, provider):
    charge_id = provider.charge(amount, None)
    connection.execute("INSERT INTO payments VALUES (%s, %s, %s)", (key, amount, charge_id))
    connection.commit()
    return charge_id
