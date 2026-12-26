"""Examples for redaction, all generated: HIDE is (text, secret), KEEP is text that must not change."""
import base64, random, string
R = random.Random(7); L, D = string.ascii_letters, string.digits; A = L + D; HEX = "0123456789abcdef"
def r(n, chars=A): return "".join(R.choice(chars) for _ in range(n))
def pw(): return r(3) + R.choice("!%^*") + r(4) + "7"
HIDE = []; KEEP = []
def token(prefix, n, chars=A, tail=""): s = r(n, chars); HIDE.append(("use %s%s%s now" % (prefix, s, tail), s))
for p in ("sk-ant-api03-", "sk-proj-", "sk-svcacct-", "sk-or-v1-", "sk-lf-"): token(p, 44, A); token(p, 44, L)
for p, n in (("sk-", 48), ("sk_live_", 24), ("rk_test_", 24), ("ghp_", 36), ("gho_", 36), ("ghs_", 36), ("hf_", 34), ("npm_", 36), ("gsk_", 52), ("xai-", 60), ("r8_", 37), ("pplx-", 48), ("tvly-dev-", 32), ("lin_api_", 40), ("glpat-", 20), ("AIza", 35), ("ya29.", 60), ("ya29.a0_", 60)): token(p, n)
for p, n in (("ghp_", 36), ("hf_", 34), ("glpat-", 20), ("ya29.", 60), ("AIza", 35)): token(p, n, L)
for p, n in (("fc-", 32), ("dop_v1_", 64), ("shpat_", 32), ("sbp_", 40)): token(p, n, HEX)
for p in ("AKIA", "ASIA"): token(p, 16, string.ascii_uppercase + "234567")
token("github_pat_", 22, A, "_" + r(59)); token("xoxb-", 12, D, "-" + r(24)); token("pypi-AgEIcHlwaS5vcmc", 60); token("AGE-SECRET-KEY-1", 58, string.ascii_uppercase + D); token("whsec_", 32)
HIDE += [("t st.%s.%s x" % (a, b), b) for a, b in ((r(24, HEX), r(32, HEX)), (r(24, L), r(32, L)), ("-".join(r(n, HEX) for n in (8, 4, 4, 4, 12)), r(32, HEX)))]
j = r(30); HIDE.append(("eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0." + j, j))
for u in (r(5) + ":" + pw(), "api:" + r(30, L)): s = base64.b64encode(u.encode()).decode(); HIDE.append(("Authorization: Basic " + s, s.rstrip("=")))
for f in ("Bearer %s", "authorization: bearer %s,"): s = r(20) + "4"; HIDE.append((f % s, s))
for f in ("password=%s", "PGPASSWORD=%s cmd", "db_password: %s", '{"password": "%s"}', '{\\"passwd\\":\\"%s\\"}', "Pwd=%s;Server=x", "DB_PWD=%s", "tool --password %s", "mysql://u:%s@h/db", "amqp://u:%s@h:5672?x=1", "PWD='%s'"): s = pw(); HIDE.append((f % s, s))
for f in ('{"client_secret":"%s"}', "api_key = '%s'", "X-Api-Key: %s", "AWS_SECRET_ACCESS_KEY=%s", "AccountKey=%s==;", "auth_token => \"%s\"", "--token %s"): s = r(30) + "5"; HIDE.append((f % s, s))
HIDE += [('{"password": "foo\\"bar99secret"}', "bar99secret"), ('{\\"password\\": \\"foo\\\\\\"bar98secret\\"}', "bar98secret"), ('{"password": "end97slash\\\\", "a": "b"}', "end97slash"), ("password: 'three words 96'", "words 96"),
    ("AWS_SECRET_ACCESS_KEY=/" + "Zk3" * 13, "Zk3Zk3"), ("password=" + "\\" * 15 + '"deep94quote', "deep94quote"), ("redis://u:p?ss95word@h", "ss95word"), ("password: correcthorse", "correcthorse")]
pem = r(64); HIDE += [("x\\n-----BEGIN %sPRIVATE KEY-----\\n%s\\n-----END %sPRIVATE KEY-----" % (k, pem, k), pem) for k in ("", "RSA ", "EC ", "OPENSSH ")]
KEEP += ["Basic Authentication", "basic understanding", "Basic Configuration", "Bearer Authentication", "Bearer AuthenticationScheme", "bearer 2026-12-25", "PWD=/home/user/project", "pwd: /Users/dev/code/app2", "PWD=/w1/x", "OLDPWD=/srv/x9", "pwd=C:/Users/dev/p1", 'pwd: "C:\\Users\\dev\\p1"', '"pwd":"/home/dev/p2"',
    "PWD=~/code/p3", "secret: /run/secrets/db1", "token = ./fixtures/token1.txt", "password: ../a/b1", "api_key: /etc/keys/a1", "password: invalid", "password: incorrect", "Password: required", "password: missing", "password: string", "token: expired", "https://example.com:8080?email=foo@bar.com", "http://h:80#a@b", "https://h?a=b:c@d",
    "https://example.com/a:b@c", "git@github.com:a/b.git", "ssh://git@github.com:22/a", "fc-2026-12-25-release-notes", "sk-fading-circle-container-12", "npm_config_registry_url_2_x", "npm_package_dependencies_react18", "hf_transformers_model_name_v2_large", "risk-based-approach-with-a-long-name-2", "pypi-release-2026-12-25-notes-for-all-users",
    "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxx", "sk-ant-your-key-goes-here-please", "ghp_" + "x" * 36, "sk-proj-" + "A" * 40, "hf_" + "0" * 34, "st.session_state.some_quite_long_variable_name_1", "st.markdown_with_a_long_function.and_another_long_function_name", "max_tokens: 4096", "input_tokens=123456789012", "token usage: 1234567", "token_count: 99887766",
    "const token = getToken()", "password=$DB_PASSWORD", "password=${PW1}", "api_key = os.environ['X1']", "password: req.body.password", "sha 0123456789abcdef0123456789abcdef01234567", "id 123e4567-e89b-12d3-a456-426614174000", "if (secret == other9999) {", "tokenize(secretary)", "key: value1234567", "----- summary 2026 -----", "-----BEGIN CERTIFICATE-----", "a -- b --token"]
# Repeated 1 MB of each: the time must grow with the length only.
PREFIXES = ["sk-", "sk-ant-", "sk-proj-", "sk-svcacct-", "sk-admin-", "sk-or-", "sk-lf-", "sk_live_", "sk_test_", "rk_live_", "rk_test_", "github_pat_", "ghp_", "gho_", "ghu_", "ghs_", "ghr_", "glpat-", "xoxb-", "xoxp-", "xoxa-", "xoxr-", "xoxs-", "xapp-", "AIza", "ya29.", "hf_", "npm_", "pypi-", "pypi-AgE", "dop_v1_", "shpat_", "whsec_",
    "AGE-SECRET-KEY-", "gsk_", "xai-", "r8_", "pplx-", "tvly-", "tvly-dev-", "fc-", "lin_api_", "sbp_", "AKIA", "ASIA", "eyJ", "eyJ.", "st.", "st.a", "Bearer ", "Basic ", "://", "://a:", "://a:b?", "@", "-----BEGIN PRIVATE KEY", "-----END PRIVATE KEY", "-----BEGIN ", "-----", "-", "--token ", "\\", "\\n", '\\"']
NAMES = ["password", "passwd", "pwd", "passphrase", "secret", "token", "apikey", "api_key", "accesskey", "access_key", "accountkey", "private_key", "secret_key", "auth_key", "credential", "credentials"]
SLOW = [x + p for p in PREFIXES for x in ("", "_")] + [n + s for n in NAMES for s in ("=", ':"')] + ["token=\\\"", "token='token=\"token=`", "token=" + "\\" * 5 + '"', "".join("token=" + "\\" * k + q for k in range(16) for q in "'\"`") + "token " * 160000, "password=a.", "password: string ", "token=x ", "sk-xxxx-", "_sk-ant-xxxx"]
assert len(HIDE) >= 40 and len(KEEP) >= 40
