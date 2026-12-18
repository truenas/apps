from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .render import Render

from .deps_chromadb import ChromaConfig, ChromaContainer
from .deps_cron import CronConfig, CronContainer
from .deps_elastic import ElasticConfig, ElasticSearchContainer
from .deps_guacd import GuacdConfig, GuacdContainer
from .deps_mariadb import MariadbConfig, MariadbContainer
from .deps_meilisearch import MeiliConfig, MeilisearchContainer
from .deps_memcached import MemcachedConfig, MemcachedContainer
from .deps_mongodb import MongoDBConfig, MongoDBContainer
from .deps_perms import PermsContainer
from .deps_postgres import PostgresConfig, PostgresContainer
from .deps_redis import RedisConfig, RedisContainer
from .deps_solr import SolrConfig, SolrContainer
from .deps_tika import TikaConfig, TikaContainer


class Deps:
    def __init__(self, render_instance: "Render"):
        self._render_instance = render_instance

    def perms(self, name: str):
        return PermsContainer(self._render_instance, name)

    def postgres(self, name: str, image: str, config: PostgresConfig, perms_instance: PermsContainer):
        return PostgresContainer(self._render_instance, name, image, config, perms_instance)

    def redis(self, name: str, image: str, config: RedisConfig, perms_instance: PermsContainer):
        return RedisContainer(self._render_instance, name, image, config, perms_instance)

    def mariadb(self, name: str, image: str, config: MariadbConfig, perms_instance: PermsContainer):
        return MariadbContainer(self._render_instance, name, image, config, perms_instance)

    def mongodb(self, name: str, image: str, config: MongoDBConfig, perms_instance: PermsContainer):
        return MongoDBContainer(self._render_instance, name, image, config, perms_instance)

    def meilisearch(self, name: str, image: str, config: MeiliConfig, perms_instance: PermsContainer):
        return MeilisearchContainer(self._render_instance, name, image, config, perms_instance)

    def elasticsearch(self, name: str, image: str, config: ElasticConfig, perms_instance: PermsContainer):
        return ElasticSearchContainer(self._render_instance, name, image, config, perms_instance)

    def solr(self, name: str, image: str, config: SolrConfig, perms_instance: PermsContainer):
        return SolrContainer(self._render_instance, name, image, config, perms_instance)

    def tika(self, name: str, image: str, config: TikaConfig):
        return TikaContainer(self._render_instance, name, image, config)

    def memcached(self, name: str, image: str, config: MemcachedConfig):
        return MemcachedContainer(self._render_instance, name, image, config)

    def guacd(self, name: str, image: str, config: GuacdConfig):
        return GuacdContainer(self._render_instance, name, image, config)

    def cron(self, name: str, image: str, config: CronConfig):
        return CronContainer(self._render_instance, name, image, config)

    def chromadb(self, name: str, image: str, config: ChromaConfig, perms_instance: PermsContainer):
        return ChromaContainer(self._render_instance, name, image, config, perms_instance)
