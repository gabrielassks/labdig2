"""
Testes do registro de partidas e da API do servidor (LiteralMente 2.0 - Semana 3).
Executar a partir da raiz do repositorio:
    python3 -m unittest discover -s sem3/testes -v
"""
import asyncio
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))

import servidor  # noqa: E402


class RelogioFalso:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def avancar(self, segundos):
        self.t += segundos


def agora_fixo():
    return datetime(2026, 11, 10, 21, 30, 5, tzinfo=timezone(timedelta(hours=-3)))


class BaseRegistro(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pasta = self.tmp.name
        self.relogio = RelogioFalso()
        self._wpp_original = servidor.WPP_HABILITADO
        servidor.WPP_HABILITADO = False
        servidor.reiniciar_decodificador()
        servidor.clientes_ws.clear()
        servidor.registro = servidor.RegistroPartidas(
            self.pasta, origem="simulacao", relogio=self.relogio, agora=agora_fixo)

    def tearDown(self):
        servidor.WPP_HABILITADO = self._wpp_original
        servidor.registro = None
        self.tmp.cleanup()

    def enviar(self, texto, avancar=0.0):
        self.relogio.avancar(avancar)
        with contextlib.redirect_stdout(io.StringIO()):
            asyncio.run(servidor.processar_fluxo_caracteres(texto))

    def arquivos(self):
        return sorted(f for f in os.listdir(self.pasta) if f.endswith(".json"))

    def carregar(self, nome):
        with open(os.path.join(self.pasta, nome), encoding="utf-8") as f:
            return json.load(f)


class TestRegistroPartidas(BaseRegistro):
    def test_partida_completa(self):
        # (veredito, distancia) por fase -> pontos esperados
        fases = [("1", "020", 20), ("0", "080", 0), ("1", "045", 15), ("1", "999", 10),
                 ("1", "010", 20), ("0", "015", 0), ("1", "070", 10)]
        self.enviar("R")
        self.enviar("M")
        self.enviar("S")
        for i, (v, d, _) in enumerate(fases):
            self.enviar(f"{v}D{d}\r\n", avancar=5.0)
            self.enviar("P" if i < 6 else "F", avancar=1.0)

        arqs = self.arquivos()
        self.assertEqual(len(arqs), 1)
        p = self.carregar(arqs[0])
        self.assertEqual(p["id"], "2026-11-10_21-30-05")
        self.assertEqual(p["status"], "completa")
        self.assertEqual(p["modo"], "FOTO")
        self.assertEqual(p["origem"], "simulacao")
        self.assertEqual(len(p["rodadas"]), 7)
        self.assertEqual([r["pontos"] for r in p["rodadas"]], [f[2] for f in fases])
        self.assertEqual([r["fase"] for r in p["rodadas"]], list(range(1, 8)))
        self.assertTrue(p["rodadas"][3]["timeout"])
        self.assertIsNone(p["rodadas"][3]["distancia_cm"])
        self.assertEqual(p["rodadas"][3]["peso"], 1.0)
        # 5 s ate a resposta, menos o atraso de transicao da interface
        self.assertEqual(p["rodadas"][0]["tempo_resposta_ms"], 5000 - servidor.ATRASO_TRANSICAO_MS)
        r = p["resumo"]
        self.assertEqual(r["pontos"], 75)
        self.assertEqual(r["acertos"], 5)
        self.assertEqual(r["nivel"], 3)
        self.assertEqual(r["titulo"], "Comunicador Confiante")
        self.assertEqual(r["distancia_media_cm"], round((20 + 80 + 45 + 10 + 15 + 70) / 6, 1))
        self.assertEqual(p["eventos"][0], {"t_ms": 0, "ev": "S"})
        self.assertEqual(p["eventos"][-1]["ev"], "F")

    def test_modo_video(self):
        self.enviar("M")
        self.enviar("V")
        self.enviar("S")
        self.enviar("1D025\r\n", avancar=2)
        self.enviar("R")
        p = self.carregar(self.arquivos()[0])
        self.assertEqual(p["modo"], "VIDEO")
        self.assertEqual(p["status"], "interrompida")

    def test_reset_sem_rodadas_nao_salva(self):
        self.enviar("MS")
        self.enviar("R")
        self.assertEqual(self.arquivos(), [])

    def test_botao_iniciar_antes_da_partida(self):
        # 'R' (tela escura) -> 'I' (botao iniciar: tela de titulo) -> 'M' -> 'S'
        self.enviar("R")
        self.enviar("I")
        self.assertEqual(self.arquivos(), [])
        self.assertFalse(servidor.registro.estado()["ativa"])
        self.enviar("MS")
        self.enviar("1D020\r\n", avancar=2)
        self.enviar("F")
        p = self.carregar(self.arquivos()[0])
        self.assertEqual(p["status"], "completa")
        self.assertEqual(p["rodadas"][0]["pontos"], 20)
        self.assertNotIn("I", [e["ev"] for e in p["eventos"]])

    def test_botao_sistema_interrompe_partida_e_volta_ao_logo(self):
        # Durante a partida, 'botao_sistema' envia 'I' para interromper e voltar ao logo
        self.enviar("MVS")
        self.enviar("1D025\r\n", avancar=2)
        self.enviar("I")
        p = self.carregar(self.arquivos()[0])
        self.assertEqual(p["modo"], "VIDEO")
        self.assertEqual(p["status"], "interrompida")
        self.assertEqual(p["eventos"][-1]["ev"], "I")
        self.assertFalse(servidor.registro.estado()["ativa"])
        self.assertEqual(servidor.registro.estado()["modo"], "FOTO")

    def test_troca_de_modo_no_meio_interrompe(self):
        self.enviar("MS")
        self.enviar("0D050\r\n", avancar=3)
        self.enviar("P")
        self.enviar("M")  # FPGA voltou para a selecao de modo
        p = self.carregar(self.arquivos()[0])
        self.assertEqual(p["status"], "interrompida")
        self.assertEqual(len(p["rodadas"]), 1)
        self.assertEqual(p["rodadas"][0]["peso"], 1.5)
        self.assertEqual(p["rodadas"][0]["pontos"], 0)

    def test_pacote_quebrado_entre_leituras(self):
        self.enviar("MS")
        self.enviar("1D0", avancar=4)
        self.enviar("20\r\n")
        self.enviar("F")
        p = self.carregar(self.arquivos()[0])
        r = p["rodadas"][0]
        self.assertTrue(r["acertou"])
        self.assertEqual(r["distancia_cm"], 20)
        self.assertEqual(r["pontos"], 20)
        # Os digitos '0' de D020 nao podem virar eventos de erro
        self.assertEqual(len(p["rodadas"]), 1)

    def test_distancia_avulsa_nao_vira_rodada(self):
        self.enviar("MS")
        self.enviar("D030\r\n")
        self.enviar("1D010\r\n", avancar=1)
        self.enviar("F")
        p = self.carregar(self.arquivos()[0])
        self.assertEqual(len(p["rodadas"]), 1)
        self.assertEqual(p["rodadas"][0]["distancia_cm"], 10)

    def test_ids_nao_colidem(self):
        for _ in range(2):
            self.enviar("MS")
            self.enviar("1D010\r\n", avancar=1)
            self.enviar("F")
        self.assertEqual(self.arquivos(), ["2026-11-10_21-30-05-2.json", "2026-11-10_21-30-05.json"])

    def test_estado_ao_vivo(self):
        self.assertFalse(servidor.registro.estado()["ativa"])
        self.enviar("VS")
        self.enviar("1D010\r\n", avancar=1)
        self.enviar("P")
        e = servidor.registro.estado()
        self.assertTrue(e["ativa"])
        self.assertEqual(e["fase"], 2)
        self.assertEqual(e["pontos"], 20)
        self.assertEqual(e["modo"], "VIDEO")

    def test_niveis_alinhados_com_a_barra(self):
        self.assertEqual(servidor.obter_nivel(34)[0], 1)
        self.assertEqual(servidor.obter_nivel(35)[0], 2)
        self.assertEqual(servidor.obter_nivel(70)[0], 3)
        self.assertEqual(servidor.obter_nivel(105)[0], 4)
        self.assertEqual(servidor.obter_nivel(140)[0], 4)


class TestApi(BaseRegistro):
    def gerar_partida(self):
        self.enviar("MS")
        self.enviar("1D010\r\n", avancar=1)
        self.enviar("F")
        return self.arquivos()[0][:-5]

    def api(self, metodo, caminho, corpo=b"", exemplo=None):
        return servidor.rotear_api(metodo, caminho, corpo, pasta_dados=self.pasta,
                                   pasta_exemplo=exemplo or os.path.join(self.pasta, "nao_existe"),
                                   reg=servidor.registro)

    def test_lista_e_detalhe(self):
        pid = self.gerar_partida()
        st, corpo = self.api("GET", "/api/partidas")
        self.assertEqual(st, 200)
        self.assertEqual(len(corpo["partidas"]), 1)
        self.assertNotIn("eventos", corpo["partidas"][0])
        self.assertFalse(corpo["exemplos"])
        st, det = self.api("GET", f"/api/partidas/{pid}")
        self.assertEqual(st, 200)
        self.assertIn("eventos", det)

    def test_ids_invalidos(self):
        self.gerar_partida()
        self.assertEqual(self.api("GET", "/api/partidas/..%2F..%2Fservidor")[0], 400)
        self.assertEqual(self.api("GET", "/api/partidas/../servidor")[0], 400)
        self.assertEqual(self.api("GET", "/api/partidas/abc")[0], 400)
        self.assertEqual(self.api("GET", "/api/partidas/2020-01-01_00-00-00")[0], 404)
        self.assertEqual(self.api("GET", "/api/xyz")[0], 404)

    def test_anotacao(self):
        pid = self.gerar_partida()
        st, r = self.api("POST", f"/api/partidas/{pid}/anotacao",
                         json.dumps({"apelido": "Sessão 2", "notas": "x" * 2000}).encode())
        self.assertEqual(st, 200)
        p = self.carregar(pid + ".json")
        self.assertEqual(p["apelido"], "Sessão 2")
        self.assertEqual(len(p["notas"]), 1000)
        self.assertEqual(self.api("POST", f"/api/partidas/{pid}/anotacao", b"{nope")[0], 400)

    def test_exemplos_quando_vazio(self):
        with tempfile.TemporaryDirectory() as ex:
            reg = servidor.RegistroPartidas(ex, origem="simulacao", relogio=self.relogio, agora=agora_fixo)
            for ch in "MS":
                reg.evento(ch)
            reg.evento("1")
            reg.distancia("020")
            with contextlib.redirect_stdout(io.StringIO()):
                reg.evento("F")
            st, corpo = self.api("GET", "/api/partidas", exemplo=ex)
            self.assertTrue(corpo["exemplos"])
            pid = corpo["partidas"][0]["id"]
            self.assertEqual(self.api("POST", f"/api/partidas/{pid}/anotacao", b"{}", exemplo=ex)[0], 403)

    def test_estado(self):
        st, e = self.api("GET", "/api/estado")
        self.assertEqual(st, 200)
        self.assertFalse(e["ativa"])


class TestSimulador(unittest.TestCase):
    def test_gera_partidas_validas(self):
        import simular_partidas
        with tempfile.TemporaryDirectory() as pasta:
            salvos = simular_partidas.simular(5, pasta, seed=1)
            self.assertEqual(len(salvos), 5)
            for c in salvos:
                with open(c, encoding="utf-8") as f:
                    p = json.load(f)
                for campo in ("id", "origem", "modo", "status", "inicio", "fim", "rodadas", "resumo", "eventos"):
                    self.assertIn(campo, p)
                self.assertEqual(p["origem"], "simulacao")
                self.assertEqual(p["status"], "completa")
                self.assertEqual(len(p["rodadas"]), 7)
                for r in p["rodadas"]:
                    self.assertIn(r["peso"], (1.0, 1.5, 2.0))
                    self.assertEqual(r["pontos"], int(10 * r["peso"]) if r["acertou"] else 0)
                self.assertEqual(p["resumo"]["pontos"], sum(r["pontos"] for r in p["rodadas"]))


class TestRelatorioWhatsApp(BaseRegistro):
    def setUp(self):
        super().setUp()
        servidor.WPP_HABILITADO = True

    def _gerar_dados_7_rodadas(self):
        fases = [
            ("1", "020", 20),
            ("0", "080", 0),
            ("1", "045", 15),
            ("1", "999", 10),
            ("1", "010", 20),
            ("0", "015", 0),
            ("1", "070", 10),
        ]
        servidor.WPP_HABILITADO = False
        self.enviar("RMS")
        for i, (v, d, _) in enumerate(fases):
            self.enviar(f"{v}D{d}\r\n", avancar=5.0)
            self.enviar("P" if i < 6 else "F", avancar=1.0)
        servidor.WPP_HABILITADO = True
        return self.carregar(self.arquivos()[0])

    def test_formatacao_relatorio_7_rodadas(self):
        dados = self._gerar_dados_7_rodadas()
        caminho_json = os.path.join(self.pasta, self.arquivos()[0])
        # Pode receber diretamente o caminho do arquivo .json ou o dict carregado
        msg = servidor.formatar_relatorio_whatsapp(caminho_json)
        self.assertEqual(msg, servidor.formatar_relatorio_whatsapp(dados))
        self.assertIn("*LiteralMente 2.0 — Relatório da Partida*", msg)
        self.assertIn("*75 / 140 XP*", msg)
        self.assertIn("*Acertos:* *5* | ❌ *Erros:* *2*", msg)
        self.assertIn("*Rodada 1:* ✅ *Acerto* | 🟢 *Alta confiança* _(20 cm, 2.0x)_ ➡️ *+20 XP*", msg)
        self.assertIn("*Rodada 2:* ❌ *Erro* | 🟠 *Baixa confiança* _(80 cm, 1.0x)_ ➡️ *+0 XP*", msg)
        self.assertIn("*Rodada 3:* ✅ *Acerto* | 🟡 *Média confiança* _(45 cm, 1.5x)_ ➡️ *+15 XP*", msg)
        self.assertIn("*Rodada 4:* ✅ *Acerto* | 🟠 *Baixa confiança* _(Sem eco, 1.0x)_ ➡️ *+10 XP*", msg)
        self.assertIn("*Rodada 7:* ✅ *Acerto* | 🟠 *Baixa confiança* _(70 cm, 1.0x)_ ➡️ *+10 XP*", msg)

    def test_envio_assincrono_sucesso_e_gatilho_no_f(self):
        from unittest import mock

        class_resp = mock.MagicMock()
        class_resp.status = 200
        class_resp.read.return_value = b"OK"
        class_resp.__enter__.return_value = class_resp
        class_resp.__exit__.return_value = False

        with mock.patch("urllib.request.urlopen", return_value=class_resp) as m_open:
            async def rodar_partida():
                await servidor.processar_fluxo_caracteres("MS")
                for i in range(7):
                    await servidor.processar_fluxo_caracteres("1D020\r\n")
                    await servidor.processar_fluxo_caracteres("P" if i < 6 else "F")
                self.assertIsNotNone(servidor.ultima_tarefa_wpp)
                ok = await servidor.ultima_tarefa_wpp
                self.assertTrue(ok)

            with contextlib.redirect_stdout(io.StringIO()):
                asyncio.run(rodar_partida())
            self.assertEqual(m_open.call_count, 1)

    def test_tratamento_excecoes_timeout_e_queda_de_rede(self):
        import socket
        import urllib.error
        from unittest import mock

        dados = self._gerar_dados_7_rodadas()

        # 1. Timeout de rede
        with mock.patch("urllib.request.urlopen", side_effect=socket.timeout("timed out")):
            saida = io.StringIO()
            with contextlib.redirect_stdout(saida):
                ok = asyncio.run(servidor.enviar_relatorio_whatsapp_async(dados, timeout_s=0.2))
            self.assertFalse(ok)
            self.assertIn("Limite de tempo excedido", saida.getvalue())

        # 2. Queda de internet (URLError)
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Network unreachable")):
            saida = io.StringIO()
            with contextlib.redirect_stdout(saida):
                ok = asyncio.run(servidor.enviar_relatorio_whatsapp_async(dados, timeout_s=0.2))
            self.assertFalse(ok)
            self.assertIn("Queda de conexão", saida.getvalue())

        # 3. Instabilidade da API (HTTPError 503)
        erro_http = urllib.error.HTTPError(
            url="https://api.callmebot.com", code=503, msg="Service Unavailable", hdrs=None, fp=None
        )
        with mock.patch("urllib.request.urlopen", side_effect=erro_http):
            saida = io.StringIO()
            with contextlib.redirect_stdout(saida):
                ok = asyncio.run(servidor.enviar_relatorio_whatsapp_async(dados, timeout_s=0.2))
            self.assertFalse(ok)
            self.assertIn("HTTP 503", saida.getvalue())

    def test_wa_me_sem_numero_fixo(self):
        self.assertEqual(servidor.WPP_TUTOR_PHONE, "")
        self.assertTrue(servidor.gerar_link_whatsapp("oi").startswith("https://wa.me/?text="))

    def test_api_relatorio_qr_aponta_para_dashboard_da_partida(self):
        self._gerar_dados_7_rodadas()
        servidor.RELATORIO_HOST = "192.168.0.10"
        try:
            status, resp = servidor.rotear_api("GET", "/api/relatorio-qr", pasta_dados=self.pasta)
        finally:
            servidor.RELATORIO_HOST = ""
        self.assertEqual(status, 200)
        pid = os.path.splitext(self.arquivos()[0])[0]
        self.assertEqual(resp["id"], pid)
        self.assertIn(f"192.168.0.10", resp["url"])
        self.assertIn(f"/web/dashboard.html?id={pid}&relatorio=1", resp["url"])
        self.assertEqual(resp["url_local"], f"/web/dashboard.html?id={pid}&relatorio=1")
        self.assertNotIn("wa.me", resp["qr_url"].replace("%2F", "/").split("data=")[0])

    def test_certificado_autoassinado_inclui_ip(self):
        try:
            import cryptography  # noqa: F401
        except ImportError:
            self.skipTest("cryptography não instalado")
        import tempfile
        from cryptography import x509
        with tempfile.TemporaryDirectory() as d:
            cert_p, key_p = servidor.garantir_certificado(d, "192.168.0.10")
            self.assertTrue(os.path.isfile(key_p))
            cert = x509.load_pem_x509_certificate(open(cert_p, "rb").read())
            sans = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
            self.assertIn("192.168.0.10", [str(i) for i in sans.get_values_for_type(x509.IPAddress)])
            self.assertEqual(servidor.garantir_certificado(d, "192.168.0.10"), (cert_p, key_p))

    def test_ordem_prioridade_json(self):
        # 3a prioridade (fallback): sem partidas em pasta_dados, usa o mais recente de dados/exemplo/
        c3 = servidor.obter_json_partida_para_envio(pasta_dados=self.pasta)
        self.assertIsNotNone(c3)
        self.assertTrue(c3.endswith("2026-11-09_14-32-49.json"))

        # 2a prioridade: havendo partida em dados/partidas/, prefere o mais recente de la
        self._gerar_dados_7_rodadas()
        c2 = servidor.obter_json_partida_para_envio(pasta_dados=self.pasta)
        self.assertEqual(os.path.dirname(c2), self.pasta)

        # 1a prioridade: caminho_salvo explicito da partida recem-concluida
        c1 = servidor.obter_json_partida_para_envio(caminho_salvo=c3, pasta_dados=self.pasta)
        self.assertEqual(c1, c3)


class SerialFalsa:
    def __init__(self):
        self.escritos = []

    def write(self, dados):
        self.escritos.append(dados)
        return len(dados)


class TestControleUSB(unittest.TestCase):
    """Plano B: joystick USB no PC repassado ao UART_RX da FPGA."""

    def setUp(self):
        self._fpga, self._controle = servidor.fpga_global, servidor.CONTROLE_GLOBAL
        self.serial = SerialFalsa()

    def tearDown(self):
        servidor.fpga_global, servidor.CONTROLE_GLOBAL = self._fpga, self._controle

    def repassar(self, msg):
        with contextlib.redirect_stdout(io.StringIO()):
            return servidor.repassar_botao_usb(msg)

    def test_botao_vai_para_a_fpga_com_controle_usb(self):
        servidor.fpga_global, servidor.CONTROLE_GLOBAL = self.serial, "usb"
        for b in ("3", "S", "I", "R"):
            self.assertTrue(self.repassar("BTN:" + b))
        self.assertEqual(self.serial.escritos, [b"3", b"S", b"I", b"R"])

    def test_ignorado_com_controle_impresso(self):
        servidor.fpga_global, servidor.CONTROLE_GLOBAL = self.serial, "impresso"
        self.assertTrue(self.repassar("BTN:1"))
        self.assertEqual(self.serial.escritos, [])

    def test_botao_desconhecido_ignorado(self):
        servidor.fpga_global, servidor.CONTROLE_GLOBAL = self.serial, "usb"
        for msg in ("BTN:9", "BTN:", "BTN:12", "BTN:D015"):
            self.assertTrue(self.repassar(msg))
        self.assertEqual(self.serial.escritos, [])

    def test_sem_fpga_nao_escreve(self):
        servidor.fpga_global, servidor.CONTROLE_GLOBAL = None, "usb"
        self.assertTrue(self.repassar("BTN:1"))

    def test_mensagem_comum_nao_e_botao_usb(self):
        servidor.fpga_global, servidor.CONTROLE_GLOBAL = self.serial, "usb"
        self.assertFalse(self.repassar("1D015"))
        self.assertFalse(self.repassar("M"))
        self.assertEqual(self.serial.escritos, [])


if __name__ == "__main__":
    unittest.main()
