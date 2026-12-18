"""Dependency-free local HTTP interface for TaskFlow."""
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
from .service import ValidationError

CSS = """<style>
:root{color-scheme:light}body{font-family:system-ui,Arial;background:#f2f5fa;color:#1e2b3f;margin:0}
main{max-width:1030px;margin:35px auto;padding:0 18px}header{background:#15243d;color:white;padding:28px;border-radius:16px}
h1{margin:0 0 6px;font-size:30px}header p{margin:0;color:#d5e3f2}
.columns{display:grid;grid-template-columns:1.5fr 1fr;gap:18px;margin-top:20px}.panel{background:white;border:1px solid #e4eaf3;border-radius:14px;padding:22px;margin-bottom:18px;box-shadow:0 4px 16px #1c32500b}
label{display:block;font-weight:600;font-size:13px;margin:13px 0 5px}input,textarea,select{box-sizing:border-box;width:100%;padding:10px;border:1px solid #c8d2e2;border-radius:8px;font:inherit}
textarea{min-height:68px;resize:vertical}button{border:0;background:#2360aa;color:white;padding:10px 15px;border-radius:8px;cursor:pointer;font-weight:600}
button.danger{background:#ac3451}button.gray{background:#54647b}.task{border:1px solid #e0e7f1;border-radius:10px;padding:14px;margin:13px 0}.task h3{margin:0 0 6px}.task p{margin:6px 0}.task .meta{color:#60748c;font-size:12px}.actions{display:flex;gap:7px;margin-top:12px}.actions form{display:inline}.muted{color:#6a7787}.flash{background:#e5f8ed;border:1px solid #acd9bc;padding:12px;border-radius:8px;margin-top:16px}.flash.err{background:#ffedf0;border-color:#efb6be}.pill{font-size:11px;padding:3px 7px;background:#e8f0ff;border-radius:20px}.done{opacity:.68}.overdue{color:#b62b43;font-weight:700}nav a{color:#2360aa;margin-right:13px}li{margin:8px 0;font-size:13px}@media(max-width:750px){.columns{grid-template-columns:1fr}}
</style>"""

def render_page(service, message="", error=False, status="all", sort="deadline"):
    tasks = service.list_tasks(status, sort)
    projects = service.repository.list_projects(service.owner_id)
    notes = service.repository.list_notifications(service.owner_id)
    events = service.repository.list_activities(service.owner_id)
    cards = []
    for t in tasks:
        flag = '<span class="overdue">OVERDUE</span>' if t.overdue else ''
        done = t.status == "done"
        actions = ('<form method="post" action="/tasks/{}/complete"><button type="submit">Complete</button></form>'.format(t.id) if not done else '')
        actions += '<form method="post" action="/tasks/{}/delete"><button class="danger" type="submit">Delete</button></form>'.format(t.id)
        cards.append(f'''<article class="task {'done' if done else ''}"><h3>{escape(t.title)} <span class="pill">{escape(t.kind)}</span></h3>
<p>{escape(t.description)}</p><p class="meta">{escape(t.project_name)} · Due: {escape(t.due_date)} · {escape(t.status)} {flag}</p>
<div class="actions">{actions}</div></article>''')
    proj_options = ''.join(f'<option value="{p["id"]}">{escape(p["name"])}</option>' for p in projects)
    notify_html = ''.join(f'<li>{escape(n["message"])}</li>' for n in notes) or '<li>No notifications yet</li>'
    events_html = ''.join(f'<li>{escape(e["event_type"])}: {escape(e["details"])}</li>' for e in events) or '<li>No activity yet</li>'
    notice = f'<div class="flash {"err" if error else ""}">{escape(message)}</div>' if message else ''
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>TaskFlow</title>{CSS}</head><body>
<main><header><h1>TaskFlow</h1><p>Study tasks, deadlines and priorities — local demo</p></header>{notice}
<div class="columns"><section><div class="panel"><h2>My tasks ({len(tasks)})</h2><nav><a href="/?status=all&sort={sort}">All</a><a href="/?status=open&sort={sort}">Open</a><a href="/?status=done&sort={sort}">Done</a></nav>
<form method="get" action="/"><input type="hidden" name="status" value="{status}"><label>Sorting</label><select name="sort"><option value="deadline" {'selected' if sort=='deadline' else ''}>Deadline</option><option value="priority" {'selected' if sort=='priority' else ''}>Priority</option></select><p><button class="gray" type="submit">Apply sort</button></p></form>
{''.join(cards) if cards else '<p class="muted">No matching tasks yet.</p>'}</div></section>
<aside><div class="panel"><h2>Add a task</h2><form method="post" action="/tasks"><label>Title</label><input name="title" maxlength="100" required>
<label>Details</label><textarea name="description" maxlength="500"></textarea><label>Project</label><select name="project_id">{proj_options}</select>
<label>Deadline</label><input type="date" name="due_date" required><label>Type</label><select name="kind"><option value="standard">Standard</option><option value="urgent">Urgent</option></select>
<p><button type="submit">Create task</button></p></form></div><div class="panel"><h2>Notifications</h2><ul>{notify_html}</ul></div>
<div class="panel"><h2>Recent activity</h2><ul>{events_html}</ul></div></aside></div>
<footer class="muted"><small>Local educational prototype · One demo account · Not for public deployment</small></footer></main></body></html>'''

def make_handler(service):
    class Handler(BaseHTTPRequestHandler):
        def send_html(self, body, status_code=200):
            content = body.encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; form-action 'self'")
            self.end_headers()
            self.wfile.write(content)

        def redirect(self, location):
            self.send_response(303)
            self.send_header("Location", location)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self):
            parsed = urlparse(self.path)
            if parsed.path != "/":
                return self.send_html("<h1>Not Found</h1>", 404)
            qs = parse_qs(parsed.query)
            status = qs.get("status", ["all"])[0]
            sort = qs.get("sort", ["deadline"])[0]
            try:
                return self.send_html(render_page(service, status=status, sort=sort))
            except ValidationError as exc:
                return self.send_html(render_page(service, message=str(exc), error=True), 400)

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 <= length <= 8192:
                return self.send_html("<h1>Invalid request size</h1>", 413)
            params = parse_qs(self.rfile.read(length).decode("utf-8"), keep_blank_values=True)
            data = {k: v[0] for k, v in params.items()}
            path = urlparse(self.path).path
            try:
                if path == "/tasks":
                    service.create_task(data.get("title", ""), data.get("description", ""),
                                        data.get("due_date", ""), data.get("project_id", ""), data.get("kind", "standard"))
                elif path.startswith("/tasks/"):
                    parts = path.strip("/").split("/")
                    if len(parts) != 3 or parts[0] != "tasks" or not parts[1].isdigit():
                        return self.send_html("<h1>Not Found</h1>", 404)
                    task_id = int(parts[1])
                    if parts[2] == "complete":
                        success = service.complete_task(task_id)
                    elif parts[2] == "delete":
                        success = service.delete_task(task_id)
                    else:
                        return self.send_html("<h1>Not Found</h1>", 404)
                    if not success:
                        return self.send_html("<h1>Task not found or already completed</h1>", 404)
                else:
                    return self.send_html("<h1>Not Found</h1>", 404)
            except (ValidationError, ValueError) as exc:
                return self.send_html(render_page(service, message=str(exc), error=True), 400)
            return self.redirect("/")
    return Handler

def serve(service, host="127.0.0.1", port=8000):
    httpd = ThreadingHTTPServer((host, port), make_handler(service))
    print(f"TaskFlow is available at http://{host}:{port}")
    httpd.serve_forever()
