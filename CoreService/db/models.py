from sqlalchemy import (
    MetaData,
    Table,
    Column,
    BigInteger,
    Integer,
    Index
)
from sqlalchemy.dialects.postgresql import JSONB


metadata = MetaData()

subscriptions = Table(
    "subscriptions",
    metadata,
    Column(
        "user_id",
        BigInteger,
        primary_key=True
    ),
    Column(
        "service_id",
        Integer,
        primary_key=True
    ),
    Column(
        "params",
        JSONB,
    ), 
)

Index("idx_subs_params_gin", subscriptions.c.params, postgresql_using="gin")