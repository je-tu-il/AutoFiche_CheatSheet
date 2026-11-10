"""
AutoFiche CheatSheet - Backend Server avec Authentification & Gestion des Comptes (Payload JWT)
Port: 8095
"""
import os, sys, json, http.server, socketserver, urllib.parse, urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from auth_engine import AuthEngine, handle_auth_routes, get_authenticated_user

PORT = 8095
auth_engine = AuthEngine(os.path.join(BASE_DIR, "accounts.db"))

SAMPLE_COURS = """
# RESUME ALGORITHMIQUE & COMPLEXITE (BUT INFORMATIQUE)
1. Notations asymptotiques :
- O(1) : Temps constant (acces tableau)
- O(log n) : Recherche dichotomique
- O(n) : Parcours sequentiel
- O(n log n) : Tri fusion (MergeSort), Tri rapide moyen (QuickSort)
- O(n^2) : Tri a bulles, selection
2. Structures de donnees :
- Pile (LIFO) : push, pop en O(1)
- File (FIFO) : enqueue, dequeue en O(1)
- Table de hachage : insertion/recherche en O(1) moyen, O(n) pire cas collision
- Arbre Binaire de Recherche (ABR) : recherche en O(h), h=log(n) si equilibre (AVL)
3. Theoreme Maitre pour equations de recurrence :
T(n) = a*T(n/b) + f(n)
"""

def handle_get(handler, parsed):
    if parsed.path == "/api/sample_sheet":
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps({"content": SAMPLE_COURS}).encode("utf-8"))
        return True
    
    if parsed.path == "/api/auth/me":
        ok, user_payload = get_authenticated_user(handler, auth_engine)
        if not ok:
            handler.send_response(401)
            handler.send_header("Content-Type", "application/json")
            handler.end_headers()
            handler.wfile.write(json.dumps({"success": False, "error": user_payload}).encode("utf-8"))
            return True
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps({"success": True, "user": user_payload}).encode("utf-8"))
        return True

    return False

def handle_post(handler, parsed, payload):
    # 1. Gestion des routes d'authentification (register, login, upgrade)
    if handle_auth_routes(handler, parsed, payload, auth_engine):
        return True

    # 2. Action de densification de fiches (avec deduction de credits si utilisateur connecte)
    if parsed.path == "/api/densify":
        # Verification optionnelle de compte / deduction de credit
        auth_header = handler.headers.get("Authorization", "")
        user_info = None
        if "Bearer " in auth_header:
            ok, user_payload = get_authenticated_user(handler, auth_engine)
            if ok:
                user_info = user_payload
                auth_engine.deduct_credits(user_payload["sub"], amount=1)

        raw = payload.get("text", "")
        lines = [l.strip() for l in raw.splitlines() if l.strip()]
        densified = "\n".join(lines)
        handler.send_response(200)
        handler.send_header("Content-Type", "application/json")
        handler.end_headers()
        handler.wfile.write(json.dumps({
            "status": "success",
            "densified_markdown": densified,
            "estimated_pages": 1,
            "font_size_pt": 6.5,
            "columns": 3,
            "user_authenticated": user_info is not None,
            "user_tier": user_info["tier"] if user_info else "guest"
        }).encode("utf-8"))
        return True

    return False

class CustomHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy", "service": "AutoFiche_CheatSheet", "port": PORT, "auth": "enabled"}).encode("utf-8"))
            return
        if handle_get(self, parsed):
            return
        return super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
        try:
            payload = json.loads(body)
        except Exception:
            payload = {}
        if handle_post(self, parsed, payload):
            return
        self.send_response(404)
        self.end_headers()

if __name__ == "__main__":
    socketserver.TCPServer.allow_reuse_address = True
    os.chdir(BASE_DIR)
    with socketserver.TCPServer(("", PORT), CustomHandler) as httpd:
        print(f"[AutoFiche CheatSheet] Serveur actif avec Auth sur http://localhost:{PORT}")
        httpd.serve_forever()
