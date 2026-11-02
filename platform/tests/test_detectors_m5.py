"""Pruebas de los detectores de M5 (#13 IaC, #15 SAST ligero, #17 permisos de nube).

Mismo patrón que test_detectors_fp.py: se corre la auditoría completa sobre un
objetivo temporal con fixtures SINTÉTICOS (copiados de
examples/detectores-m5/ más casos en línea) y se comprueba, por regla, qué se
marca y qué no. Los positivos prueban la regla; los negativos prueban los
controles de falso positivo (comentarios, c4a:ignore, Deny, Condition,
consultas parametrizadas, drop: [ALL], etc.).
"""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from c4a import config as config_mod
from c4a import orchestrator
from c4a.detectors import REGISTRY
from c4a.util import short_id

FIXTURES = Path(__file__).resolve().parent.parent / "examples" / "detectores-m5"

# Casos en línea que no conviene dejar como archivo de ejemplo.
INLINE = {
    # carga sin runAsNonRoot ni runAsUser → indirecta (depende del USER de la imagen)
    "inline/k8s_sin_nonroot.yaml": (
        "# FIXTURE SINTÉTICO C4A (M5)\n"
        "apiVersion: v1\nkind: Pod\nmetadata:\n  name: simple\nspec:\n"
        "  containers:\n    - name: app\n      image: nginx:1.27.0\n"
    ),
    # la misma, suprimida con c4a:ignore en la línea kind
    "inline/k8s_ignorado.yaml": (
        "# FIXTURE SINTÉTICO C4A (M5)\n"
        "apiVersion: v1\nkind: Pod  # c4a:ignore agente de nodo documentado\nmetadata:\n  name: simple\nspec:\n"
        "  containers:\n    - name: app\n      image: nginx:1.27.0\n"
    ),
    # ingreso abierto solo a 443: se observa, pero con confianza indirecta
    "inline/lb.tf": (
        "# FIXTURE SINTÉTICO C4A (M5)\n"
        'resource "aws_security_group" "lb" {\n  ingress {\n    from_port = 443\n    to_port = 443\n'
        '    cidr_blocks = ["0.0.0.0/0"]\n  }\n}\n'
    ),
    # eval/exec dentro de un literal de texto no ejecuta nada → no se marca
    "inline/cadena.js": (
        "// FIXTURE SINTÉTICO C4A (M5)\n"
        "const cp = require('child_process');\n"
        "const cmd = `node -e \"eval(Buffer.from(x).toString())\"`;\n"
        "const py = 'exec(compile(open(p).read(), p, \"exec\"))' + sufijo;\n"
    ),
    # código de prueba: fuera de la superficie expuesta (control de FP)
    "inline/app.test.js": "// FIXTURE SINTÉTICO C4A (M5)\neval(req.body.code);\n",
    # JSON que no es política IAM: no debe marcarse
    "inline/package.json": '{"name": "x", "scripts": {"build": "tsc"}, "Statement": "texto"}\n',
}


def _run(td: Path):
    target = td / "t"
    out = td / "o"
    shutil.copytree(FIXTURES, target)
    out.mkdir()
    for rel, content in INLINE.items():
        p = target / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    cfgp = td / "a.json"
    cfgp.write_text(json.dumps({
        "audit_name": "m5", "auditor": "t",
        "target": str(target), "output_root": str(out),
        "normativas": ["ISO-27001", "LEY-21663"], "detectors": ["iac", "sast", "cloud-iam"],
        "scope": {"read_only": True},
    }), encoding="utf-8")
    cfg = config_mod.load(cfgp)
    _, findings, _ = orchestrator.run_audit(cfg)
    return cfg, findings


def _fid(det: str, comp: str, rule: str) -> str:
    return short_id("F", det, comp, rule)


class TestDetectoresM5(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._td = tempfile.TemporaryDirectory()
        cls.cfg, cls.findings = _run(Path(cls._td.name))
        cls.by_id = {f.id: f for f in cls.findings}
        cls.flagged_components = {(f.source, f.component) for f in cls.findings}

    @classmethod
    def tearDownClass(cls):
        cls._td.cleanup()

    def has(self, det, comp, rule):
        return _fid(det, comp, rule) in self.by_id

    def get(self, det, comp, rule):
        return self.by_id[_fid(det, comp, rule)]

    # ---------------------------------------------------------- registro
    def test_registrados(self):
        for d in ("iac", "sast", "cloud-iam"):
            self.assertIn(d, REGISTRY)

    # --------------------------------------------------------------- IaC
    def test_iac_terraform_positivos(self):
        comp = "iac/positivo.tf"
        for rule in ("tf-open-ingress", "tf-public-storage", "tf-encryption-disabled",
                     "tf-weak-transport", "tf-public-endpoint", "tf-logging-disabled"):
            self.assertTrue(self.has("iac", comp, rule), rule)
        self.assertEqual(self.get("iac", comp, "tf-open-ingress").confidence, "direct")
        self.assertEqual(self.get("iac", comp, "tf-open-ingress").cwe, ["CWE-668"])

    def test_iac_terraform_negativos(self):
        # egress abierto, CIDR interno, acl comentada, bloque /* */, c4a:ignore → nada
        self.assertNotIn(("iac", "iac/negativo.tf"), self.flagged_components)

    def test_iac_ingreso_servicio_es_indirecto(self):
        f = self.get("iac", "inline/lb.tf", "tf-open-ingress")
        self.assertEqual(f.confidence, "indirect")
        self.assertEqual(f.status, "requires-validation")

    def test_iac_k8s_positivos(self):
        comp = "iac/k8s_positivo.yaml"
        for rule in ("k8s-privileged", "k8s-privilege-escalation", "k8s-run-as-root",
                     "k8s-host-namespace", "k8s-host-path", "k8s-dangerous-capabilities",
                     "k8s-floating-image", "k8s-rbac-wildcard"):
            self.assertTrue(self.has("iac", comp, rule), rule)
        # runAsUser: 0 explícito ya lo cubre k8s-run-as-root: no se duplica con la regla de ausencia
        self.assertFalse(self.has("iac", comp, "k8s-nonroot-not-enforced"))
        # hostPath: / se eleva a directa
        self.assertEqual(self.get("iac", comp, "k8s-host-path").confidence, "direct")

    def test_iac_k8s_negativos(self):
        self.assertNotIn(("iac", "iac/k8s_negativo.yaml"), self.flagged_components)
        self.assertNotIn(("iac", "iac/no_k8s.yaml"), self.flagged_components)

    def test_iac_k8s_ausencia_nonroot(self):
        f = self.get("iac", "inline/k8s_sin_nonroot.yaml", "k8s-nonroot-not-enforced")
        self.assertEqual(f.confidence, "indirect")
        self.assertEqual(f.status, "requires-validation")
        self.assertFalse(self.has("iac", "inline/k8s_ignorado.yaml", "k8s-nonroot-not-enforced"))

    # -------------------------------------------------------------- SAST
    def test_sast_positivos(self):
        esperado = {
            "sast/positivo.js": ("js-sql-injection", "js-cmd-injection", "js-code-injection", "js-xss-sink"),
            "sast/positivo.py": ("py-sql-injection", "py-yaml-load", "py-debug-enabled"),
            "sast/positivo.php": ("php-sql-injection", "php-xss-echo"),
            "sast/Positivo.java": ("java-sql-injection", "java-cmd-injection", "java-insecure-deser",
                                   "java-trust-all"),
        }
        for comp, reglas in esperado.items():
            for rule in reglas:
                self.assertTrue(self.has("sast", comp, rule), f"{comp}: {rule}")
        self.assertEqual(self.get("sast", "sast/positivo.js", "js-sql-injection").cwe, ["CWE-89"])

    def test_sast_negativos(self):
        for comp in ("sast/negativo.js", "sast/negativo.py", "sast/negativo.php", "sast/Negativo.java"):
            self.assertNotIn(("sast", comp), self.flagged_components, comp)

    def test_sast_controles_fp_string_y_pruebas(self):
        self.assertNotIn(("sast", "inline/cadena.js"), self.flagged_components)
        self.assertNotIn(("sast", "inline/app.test.js"), self.flagged_components)

    def test_sast_no_toca_otros_archivos(self):
        for f in self.findings:
            if f.source == "sast":
                self.assertTrue(f.component.startswith("sast/"), f.component)

    # -------------------------------------------------------------- nube
    def test_nube_aws_positivos(self):
        comp = "nube/aws_positivo.json"
        for rule in ("aws-iam-admin", "aws-iam-wildcard-action", "aws-iam-privesc",
                     "aws-iam-notaction", "aws-public-principal"):
            self.assertTrue(self.has("cloud-iam", comp, rule), rule)
        self.assertEqual(self.get("cloud-iam", comp, "aws-iam-admin").confidence, "direct")
        self.assertEqual(self.get("cloud-iam", comp, "aws-iam-privesc").status, "requires-validation")

    def test_nube_aws_negativos(self):
        # Deny, acción acotada, Principal * con Condition y Sid con c4a:ignore → nada
        self.assertNotIn(("cloud-iam", "nube/aws_negativo.json"), self.flagged_components)
        self.assertNotIn(("cloud-iam", "inline/package.json"), self.flagged_components)

    def test_nube_gcp_azure_terraform(self):
        for comp in ("nube/gcp_policy.json", "nube/gcp_policy.yaml"):
            self.assertTrue(self.has("cloud-iam", comp, "gcp-primitive-role"), comp)
            self.assertTrue(self.has("cloud-iam", comp, "gcp-public-member"), comp)
        self.assertTrue(self.has("cloud-iam", "nube/azure_role.json", "azure-wildcard-role"))
        comp = "nube/iam_positivo.tf"
        for rule in ("aws-iam-admin", "aws-iam-wildcard-action", "gcp-public-member",
                     "gcp-primitive-role", "azure-wildcard-role"):
            self.assertTrue(self.has("cloud-iam", comp, rule), rule)
        self.assertNotIn(("cloud-iam", "nube/iam_negativo.tf"), self.flagged_components)

    # --------------------------------------------------- criterios comunes
    def test_evidencia_hasheada_y_sin_conclusion(self):
        nuevos = [f for f in self.findings if f.source in ("iac", "sast", "cloud-iam")]
        self.assertGreater(len(nuevos), 30)
        for f in nuevos:
            self.assertTrue(f.evidence, f.id)
            self.assertTrue(f.cwe, f.id)
            if f.confidence == "indirect":
                self.assertEqual(f.status, "requires-validation", f.id)
            self.assertIn(f.status, ("detected", "requires-validation"), f.id)

    def test_cwe_en_catalogos(self):
        for f in self.findings:
            for cwe in f.cwe:
                self.assertIn(cwe, self.cfg.cwe, cwe)
                self.assertIn(cwe, self.cfg.cwe_map, cwe)
        # la correlación llega a controles ISO 27001:2022
        self.assertIn("A.8.20", self.get("iac", "iac/positivo.tf", "tf-open-ingress").control)
        self.assertIn("A.8.2", self.get("cloud-iam", "nube/aws_positivo.json", "aws-iam-admin").control)
        self.assertIn("A.8.28", self.get("sast", "sast/positivo.py", "py-sql-injection").control)


# Regresión de la autoauditoría (RUN-20261102T192117Z-34d7): py-cmd-exec de
# php-shell marcaba subprocess con lista de argumentos y sin shell
# (platform/c4a/custodia.py, platform/c4a/sca.py) como CRITICO.
SUBPROCESS = {
    "sin_shell.py": (
        "# FIXTURE SINTÉTICO C4A (M5)\nimport subprocess\n"
        "def run(cmd, argv):\n"
        "    subprocess.run(list(cmd), check=False, capture_output=True)\n"
        "    proc = subprocess.run(argv, capture_output=True, text=True, timeout=5)\n"
    ),
    "shell_multilinea.py": (
        "# FIXTURE SINTÉTICO C4A (M5)\nimport subprocess\n"
        "subprocess.run(\n    cmd,\n    shell=True,\n)\n"
    ),
    "os_system.py": "# FIXTURE SINTÉTICO C4A (M5)\nimport os\nos.system(cmd)\n",
}


class TestPyCmdExecSinShell(unittest.TestCase):
    def test_subprocess_sin_shell_no_se_marca(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            target, out = td / "t", td / "o"
            target.mkdir(); out.mkdir()
            for rel, content in SUBPROCESS.items():
                (target / rel).write_text(content, encoding="utf-8")
            cfgp = td / "a.json"
            cfgp.write_text(json.dumps({
                "audit_name": "m5-subprocess", "auditor": "t",
                "target": str(target), "output_root": str(out),
                "normativas": ["ISO-27001"], "detectors": ["php-shell", "sast"],
                "scope": {"read_only": True},
            }), encoding="utf-8")
            _, findings, _ = orchestrator.run_audit(config_mod.load(cfgp))
            ids = {f.id for f in findings}
            self.assertNotIn(_fid("php-shell", "sin_shell.py", "py-cmd-exec"), ids)
            self.assertNotIn(("sast", "sin_shell.py"), {(f.source, f.component) for f in findings})
            # los positivos siguen marcándose
            self.assertIn(_fid("php-shell", "shell_multilinea.py", "py-cmd-exec"), ids)
            self.assertIn(_fid("php-shell", "os_system.py", "py-cmd-exec"), ids)


if __name__ == "__main__":
    unittest.main()
