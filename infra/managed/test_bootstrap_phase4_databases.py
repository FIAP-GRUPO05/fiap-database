import unittest

from bootstrap_phase4_databases import ENVIRONMENTS, POSTGRES_SERVICES, database_name, secret_name


class BootstrapPhase4DatabasesTest(unittest.TestCase):
    def test_each_service_and_environment_has_unique_database_and_secret(self):
        names = {database_name(environment, service)
                 for environment in ENVIRONMENTS for service in POSTGRES_SERVICES}
        secrets = {secret_name(environment, service)
                   for environment in ENVIRONMENTS for service in POSTGRES_SERVICES}
        self.assertEqual(len(names), len(ENVIRONMENTS) * len(POSTGRES_SERVICES))
        self.assertEqual(len(secrets), len(names))
        self.assertIn("oficina_develop_ms_os", names)
        self.assertIn("fiap/prod/postgres-ms-billing", secrets)

    def test_unknown_service_is_rejected(self):
        with self.assertRaises(ValueError):
            database_name("prod", "bff-office")


if __name__ == "__main__":
    unittest.main()
