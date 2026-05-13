import unittest
from app import app

class TestRitaTotes(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    def test_home_status_code(self):
        """Verifica se a página inicial de login carrega"""
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)

    def test_acesso_negado_estoque(self):
        """Verifica se o sistema impede acesso ao estoque sem login"""
        response = self.app.get('/estoque', follow_redirects=True)
        # Se redirecionar para o login, o teste passa
        self.assertIn(b'Login', response.data) 

if __name__ == '__main__':
    unittest.main()