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


class TestRelatorioMqtt(BaseRegistro):
    _gerar_dados_7_rodadas = TestRelatorioWhatsApp._gerar_dados_7_rodadas

    def setUp(self):
        super().setUp()
        servidor.MQTT_HABILITADO = True
        servidor.WPP_HABILITADO = False
        servidor.RELATORIO_HOST = "192.168.0.10"

    def tearDown(self):
        servidor.RELATORIO_HOST = ""
        servidor.WPP_HABILITADO = True
        super().tearDown()

    def test_montar_relatorio_mqtt(self):
        dados = self._gerar_dados_7_rodadas()
        rel = servidor.montar_relatorio_mqtt(dados)
        self.assertEqual(rel["id"], dados["id"])
        self.assertEqual(rel["resumo"]["pontos"], 75)
        self.assertEqual(len(rel["rodadas"]), 7)
        self.assertTrue(rel["analise"])
        self.assertIn("75 / 140 XP", rel["texto"])

    def test_gatilho_no_f_publica_com_retain_e_avisa_ws(self):
        from unittest import mock
        mensagens = []

        async def captura(msg):
            mensagens.append(msg)

        publicado = {}

        def falso_publicar(topico, payload, timeout_s=None):
            publicado.update(topico=topico, payload=json.loads(payload))

        async def rodar():
            await servidor.processar_fluxo_caracteres("MS")
            for i in range(7):
                await servidor.processar_fluxo_caracteres("1D020\r\n")
                await servidor.processar_fluxo_caracteres("P" if i < 6 else "F")
            self.assertTrue(await servidor.ultima_tarefa_mqtt)

        with mock.patch.object(servidor, "_publicar_mqtt_sync", falso_publicar), \
                mock.patch.object(servidor, "broadcast_ws", captura), \
                contextlib.redirect_stdout(io.StringIO()):
            asyncio.run(rodar())
        self.assertTrue(publicado["topico"].startswith("literalmente/relatorios/"))
        self.assertEqual(publicado["payload"]["id"], publicado["topico"].split("/")[-1])
        qr = [m for m in mensagens if m.startswith("RELATORIO_QR:")]
        self.assertEqual(len(qr), 1)
        self.assertIn("192.168.0.10:8000/web/relatorio.html?id=", json.loads(qr[0][13:])["url"])

    def test_broker_fora_do_ar_nao_levanta(self):
        from unittest import mock
        dados = self._gerar_dados_7_rodadas()
        for erro in (ConnectionRefusedError("recusado"), TimeoutError("lento"), RuntimeError("sem paho")):
            with mock.patch.object(servidor, "_publicar_mqtt_sync", side_effect=erro), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertFalse(asyncio.run(servidor.publicar_relatorio_mqtt_async(dados)))

    def test_api_relatorio_qr(self):
        status, corpo = servidor.rotear_api("GET", "/api/relatorio-qr", pasta_dados=self.pasta)
        self.assertEqual(status, 200)
        self.assertIn("/web/relatorio.html?id=", corpo["url"])
        self.assertTrue(corpo["qr_url"].startswith("https://api.qrserver.com/"))


if __name__ == "__main__":
    unittest.main()
