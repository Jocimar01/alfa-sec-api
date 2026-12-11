"""Limiter partilhado por app.main e pelos routers que aplicam rate limiting
(ex.: app.routers.auth). Fica num módulo próprio para evitar importação
circular entre app.main e os routers que ele próprio regista."""
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
