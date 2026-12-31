from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .render import Render

from .deps_chromadb import ChromaConfig, ChromaContainer
from .deps_clickhouse import ClickhouseConfig, ClickhouseContainer
from .deps_cron import CronConfig, CronContainer
from .deps_elastic import ElasticConfig, ElasticSearchContainer
from .deps_gotenberg import GotenbergConfig, GotenbergContainer
from .deps_guacd import GuacdConfig, GuacdContainer
from .deps_mariadb import MariadbConfig, MariadbContainer
from .deps_meilisearch import MeiliConfig, MeilisearchContainer
from .deps_memcached import MemcachedConfig, MemcachedContainer
from .deps_mongodb import MongoDBConfig, MongoDBContainer
from .deps_perms import PermsContainer
from .deps_postgres import PostgresConfig, PostgresContainer
from .deps_rabbitmq import RabbitmqConfig, RabbitmqContainer
from .deps_redis import RedisConfig, RedisContainer
from .deps_solr import SolrConfig, SolrContainer
from .deps_tika import TikaConfig, TikaContainer


class Deps:
    def __init__(self, render_instance: "Render"):
        self._render_instance = render_instance

    def perms(self, name: str):
        return PermsContainer(self._render_instance, name)

    def postgres(self, name: str, config: PostgresConfig, perms_instance: PermsContainer):
        return PostgresContainer(self._render_instance, name, config, perms_instance)

    def redis(self, name: str, config: RedisConfig, perms_instance: PermsContainer):
        return RedisContainer(self._render_instance, name, config, perms_instance)

    def mariadb(self, name: str, config: MariadbConfig, perms_instance: PermsContainer):
        return MariadbContainer(self._render_instance, name, config, perms_instance)

    def mongodb(self, name: str, config: MongoDBConfig, perms_instance: PermsContainer):
        return MongoDBContainer(self._render_instance, name, config, perms_instance)

    def clickhouse(self, name: str, config: ClickhouseConfig, perms_instance: PermsContainer):
        return ClickhouseContainer(self._render_instance, name, config, perms_instance)

    def rabbitmq(self, name: str, config: RabbitmqConfig, perms_instance: PermsContainer):
        return RabbitmqContainer(self._render_instance, name, config, perms_instance)

    def meilisearch(self, name: str, config: MeiliConfig, perms_instance: PermsContainer):
        return MeilisearchContainer(self._render_instance, name, config, perms_instance)

    def elasticsearch(self, name: str, config: ElasticConfig, perms_instance: PermsContainer):
        return ElasticSearchContainer(self._render_instance, name, config, perms_instance)

    def solr(self, name: str, config: SolrConfig, perms_instance: PermsContainer):
        return SolrContainer(self._render_instance, name, config, perms_instance)

    def tika(self, name: str, config: TikaConfig):
        return TikaContainer(self._render_instance, name, config)

    def gotenberg(self, name: str, config: GotenbergConfig):
        return GotenbergContainer(self._render_instance, name, config)

    def memcached(self, name: str, config: MemcachedConfig):
        return MemcachedContainer(self._render_instance, name, config)

    def guacd(self, name: str, config: GuacdConfig):
        return GuacdContainer(self._render_instance, name, config)

    def cron(self, name: str, config: CronConfig):
        return CronContainer(self._render_instance, name, config)

    def chromadb(self, name: str, config: ChromaConfig, perms_instance: PermsContainer):
        return ChromaContainer(self._render_instance, name, config, perms_instance)
