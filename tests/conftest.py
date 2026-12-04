import os
import threading
import pytest
from playwright.sync_api import sync_playwright
from app.banco import Banco
from app.servidor import criar_servidor


def pytest_addoption(parser):
    parser.addoption('--headed', action='store_true', help='Abrir navegador durante os testes')


@pytest.fixture
def ambiente(tmp_path):
    servidores = []
    def iniciar(hora='15:00:00'):
        banco = Banco(hora, tmp_path / f'eventos-{len(servidores)}.jsonl')
        servidor = criar_servidor(banco)
        thread = threading.Thread(target=servidor.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True)
        thread.start()
        servidores.append((servidor, thread))
        return banco, f'http://127.0.0.1:{servidor.server_port}'
    yield iniciar
    for servidor, thread in servidores:
        servidor.shutdown()
        servidor.server_close()
        thread.join(timeout=2)


@pytest.fixture(scope='session')
def pw():
    with sync_playwright() as playwright:
        yield playwright


@pytest.fixture(scope='session')
def browser(pw, pytestconfig):
    opcoes = {'headless': not pytestconfig.getoption('--headed')}
    if os.getenv('PIX_CHROMIUM_PATH'):
        opcoes['executable_path'] = os.environ['PIX_CHROMIUM_PATH']
    navegador = pw.chromium.launch(**opcoes)
    yield navegador
    navegador.close()


@pytest.fixture
def page(browser):
    contexto = browser.new_context()
    yield contexto.new_page()
    contexto.close()


@pytest.fixture
def api(pw):
    contexto = pw.request.new_context()
    yield contexto
    contexto.dispose()
