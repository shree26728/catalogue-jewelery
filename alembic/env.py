
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine

from app.database.base import Base
from app.core.config import settings

# --------------------------------------------------
# Import all database models
# These imports register tables in Base.metadata.
# --------------------------------------------------

# User, Shop and Approval models
from app.modules.users import models as user_models

# Master models
from app.modules.master import master as master_models
from app.modules.master import category_attribute_config as category_attribute_models

# Product models
from app.modules.products import product as product_models
from app.modules.products import product_variant as product_variant_models

# Cart models
from app.modules.cart import models as cart_models
from app.modules.wishlist import models as wishlist_models

# Order models
from app.modules.orders import models as order_models


# --------------------------------------------------
# Alembic configuration
# --------------------------------------------------

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


# --------------------------------------------------
# Offline migrations
# --------------------------------------------------

def run_migrations_offline() -> None:
    url = settings.DATABASE_URL

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


# --------------------------------------------------
# Online migrations
# --------------------------------------------------

def run_migrations_online() -> None:
    connectable = create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()

    connectable.dispose()


# --------------------------------------------------
# Execute migrations
# --------------------------------------------------

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

