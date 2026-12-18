from alembic import context

from lab.api.storage import database, metadata

with database().connect() as connection:
    context.configure(connection=connection, target_metadata=metadata)
    with context.begin_transaction():
        context.run_migrations()
