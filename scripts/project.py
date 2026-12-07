#!/usr/bin/env python3
"""Maintain GitHub tasks and build the Link OS public progress snapshot.

Standard library only. This program never builds or claims to validate an ISO.
"""

from __future__ import annotations

import argparse
import datetime as dt
from functools import cache
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
TASK_MARKER = re.compile(r"<!--\s*link-os-task:\s*(LOS-\d{3})\s*-->")
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def valid_hash(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_project(root=ROOT):
    catalog = read_json(root / "project/tasks.json")
    if not isinstance(catalog, dict) or catalog.get("schemaVersion") != 1:
        raise ValueError("project/tasks.json deve usar schemaVersion 1 e conter tasks.")
    return (
        read_json(root / "project/config.json"),
        catalog.get("tasks"),
        read_json(root / "project/evidence.json"),
    )


def valid_url(value):
    if not isinstance(value, str):
        return False
    try:
        parsed = urlparse(value)
        return (
            parsed.scheme == "https"
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
            and parsed.port != 0
        )
    except ValueError:
        return False


def requires_candidate(task):
    # Build prerequisites can be validated before the first ISO exists.
    # Their results are reviewed again when approving the candidate-specific G2.
    return task["phase"] in {"M2", "M3", "M4", "M5", "M6"} or task["id"] == "LOS-009"


def validate_project(config, tasks, evidence):
    if not isinstance(evidence, dict):
        raise ValueError("O arquivo de evidências deve conter um objeto JSON.")
    errors = []

    def evidence_object(value, field):
        if isinstance(value, dict):
            return value
        errors.append(f"O campo {field} deve ser um objeto JSON.")
        return None
    if not isinstance(tasks, list):
        raise ValueError("project/tasks.json: tasks deve ser uma lista.")
    phases = {m["id"] for m in config["milestones"]}
    gates = {g["id"] for g in config["gates"]}
    ids = [t["id"] for t in tasks]
    if len(ids) != len(set(ids)):
        errors.append("IDs de tarefa duplicados.")
    by_id = {t["id"]: t for t in tasks}
    for task in tasks:
        task_id = task["id"]
        if not re.fullmatch(r"LOS-\d{3}", task_id):
            errors.append(f"ID inválido: {task_id}")
        if task["phase"] not in phases:
            errors.append(f"{task_id}: fase desconhecida.")
        if task["priority"] not in {"P0", "P1", "P2"}:
            errors.append(f"{task_id}: prioridade inválida.")
        if not task.get("acceptance") or not task.get("evidenceRequired"):
            errors.append(f"{task_id}: faltam critérios ou evidências esperadas.")
        for dependency in task.get("dependencyIds", []):
            if dependency not in by_id or dependency == task_id:
                errors.append(f"{task_id}: dependência inválida {dependency}.")
        if any(gate not in gates for gate in task.get("gateIds", [])):
            errors.append(f"{task_id}: gate desconhecido.")
    visited, visiting = set(), set()

    def visit(task_id):
        if task_id in visiting:
            errors.append(f"Ciclo de dependências em {task_id}.")
            return
        if task_id in visited or task_id not in by_id:
            return
        visiting.add(task_id)
        for other in by_id[task_id].get("dependencyIds", []):
            visit(other)
        visiting.remove(task_id)
        visited.add(task_id)

    for task_id in ids:
        visit(task_id)
    for gate in config["gates"]:
        if gate.get("required") and not gate.get("taskIds"):
            errors.append(f"{gate['id']}: gate obrigatório sem tarefas.")
        for task_id in gate.get("taskIds", []):
            if task_id not in by_id:
                errors.append(f"{gate['id']}: tarefa inexistente {task_id}.")
            elif not by_id[task_id].get("required"):
                errors.append(f"{gate['id']}: tarefa opcional em gate obrigatório.")
            elif gate["id"] not in by_id[task_id].get("gateIds", []):
                errors.append(f"{gate['id']}: vínculo não recíproco com {task_id}.")
    for task in tasks:
        for gate_id in task.get("gateIds", []):
            gate = next((g for g in config["gates"] if g["id"] == gate_id), None)
            if gate and task["id"] not in gate.get("taskIds", []):
                errors.append(f"{task['id']}: vínculo não recíproco com {gate_id}.")
    candidate = evidence_object(evidence.get("candidate", {}), "candidate") or {}
    for field, pattern in [("commit", HEX40), ("sha256", HEX64)]:
        value = candidate.get(field)
        if value is not None and not valid_hash(pattern, value):
            errors.append(f"candidate.{field} inválido.")
    if candidate.get("releaseUrl") is not None and not valid_url(candidate["releaseUrl"]):
        errors.append("candidate.releaseUrl inválido.")
    for section, allowed in [("taskEvidence", set(ids)), ("gateEvidence", gates)]:
        records = evidence_object(evidence.get(section, {}), section) or {}
        for key, value in records.items():
            if key not in allowed:
                errors.append(f"Evidência de item desconhecido: {key}.")
            record = evidence_object(value, f"{section}.{key}")
            if record is None:
                continue
            if record.get("status") not in {"pending", "passed", "failed"}:
                errors.append(f"{key}: status de evidência inválido.")
            if record.get("status") == "passed":
                needed = ("commit", "environment", "validatedAt", "links", "summary")
                if any(not record.get(field) for field in needed):
                    errors.append(f"{key}: aprovação sem metadados completos.")
                if not valid_hash(HEX40, record.get("commit")):
                    errors.append(f"{key}: commit de aprovação inválido.")
                try:
                    date = dt.datetime.fromisoformat(record.get("validatedAt", "").replace("Z", "+00:00"))
                    if date.tzinfo is None:
                        errors.append(f"{key}: data sem fuso.")
                except (AttributeError, TypeError, ValueError):
                    errors.append(f"{key}: data de aprovação inválida.")
                if not isinstance(record.get("links"), list) or not all(valid_url(u) for u in record.get("links", [])):
                    errors.append(f"{key}: links de evidência inválidos.")
                needs_artifact = (
                    section == "gateEvidence" and key != "G1"
                    or section == "taskEvidence" and key in by_id
                    and requires_candidate(by_id[key])
                )
                if needs_artifact:
                    artifact = record.get("artifactSha256")
                    if not valid_hash(HEX64, artifact):
                        errors.append(f"{key}: falta SHA256 da ISO avaliada.")
    if errors:
        raise ValueError("\n".join(errors))


class GitHub:
    def __init__(self, repository, token=None):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
            raise ValueError("Repositório inválido.")
        self.repository = repository
        self.token = token

    def request(self, method, path, payload=None):
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "link-os-project-dashboard"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        body = None
        if payload is not None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        url = "https://api.github.com/repos/" + self.repository + path
        request = Request(url, data=body, headers=headers, method=method)
        try:
            with urlopen(request, timeout=45) as response:
                content = response.read()
                return json.loads(content) if content else None
        except HTTPError as exc:
            try:
                message = json.loads(exc.read()).get("message", exc.reason)
            except (ValueError, UnicodeError):
                message = exc.reason
            raise RuntimeError(f"GitHub {method} {path}: HTTP {exc.code}: {message}") from None
        except URLError as exc:
            raise RuntimeError(f"GitHub indisponível em {path}: {exc.reason}") from None

    def pages(self, path):
        result = []
        separator = "&" if "?" in path else "?"
        for page in range(1, 101):
            data = self.request("GET", f"{path}{separator}per_page=100&page={page}")
            if not isinstance(data, list):
                raise RuntimeError(f"Resposta paginada inválida: {path}")
            result.extend(data)
            if len(data) < 100:
                return result
        raise RuntimeError("Paginação excedeu 10.000 registros; coleta interrompida sem publicar dados parciais.")


def mapped_issues(issues, known_ids):
    mapped = {}
    duplicates = set()
    malformed = set()
    for issue in issues:
        if "pull_request" in issue:
            continue
        task_ids = set(TASK_MARKER.findall(issue.get("body") or ""))
        matches = task_ids & known_ids
        if len(task_ids) > 1:
            malformed.update(matches)
        elif matches:
            task_id = next(iter(matches))
            if task_id in mapped:
                duplicates.add(task_id)
            else:
                mapped[task_id] = issue
    for task_id in duplicates:
        del mapped[task_id]
    return mapped, duplicates | (malformed - mapped.keys())


def label_names(issue):
    return {label if isinstance(label, str) else label["name"] for label in issue.get("labels", [])}


def task_issue_body(task, config):
    repo_url = config["project"]["githubUrl"]
    criteria = "\n".join(f"- [ ] {item}" for item in task["acceptance"])
    proof = "\n".join(f"- {item}" for item in task["evidenceRequired"])
    dependencies = "\n".join(
        f"- [{dep}]({repo_url}/issues?{urlencode({'q': dep})})" for dep in task.get("dependencyIds", [])
    ) or "Sem dependências de execução cadastradas."
    gates = ", ".join(task.get("gateIds", [])) or "Evolução opcional; fora dos gates obrigatórios."
    return (
        f"<!-- link-os-task: {task['id']} -->\n\n"
        f"## Objetivo\n\n{task['description']}\n\n"
        f"## Critérios de aceite\n\n{criteria}\n\n"
        f"## Evidências necessárias\n\n{proof}\n\n"
        f"## Dependências\n\n{dependencies}\n\n"
        f"## Acompanhamento\n\n"
        f"- Fase: **{task['phase']}** · Prioridade: **{task['priority']}**\n"
        f"- Critérios de prontidão: **{gates}**\n"
        f"- Catálogo: [project/tasks.json]({repo_url}/blob/main/project/tasks.json)\n"
        f"- [Como registrar evidências]({repo_url}/blob/main/docs/planning/PROJECT_OPERATIONS.md)\n\n"
        "A implementação existente deve ser auditada antes de iniciar correções. Verifique o que já existe e suas evidências antes de implementar novamente.\n\n"
        "Fechar esta issue registra a entrega da tarefa. A prontidão da ISO exige também evidência revisada "
        "em project/evidence.json, vinculada ao commit e ao artefato aplicáveis. "
        "Use status:in-progress ou status:blocked para atualizar o andamento. "
        "Não inclua senhas, chaves privadas, números de série ou logs com dados pessoais."
    )


def sync_issues(config, tasks, github, dry_run=False):
    if not github.token and not dry_run:
        raise ValueError("GH_TOKEN ou GITHUB_TOKEN com issues:write é necessário para sincronizar tarefas.")
    mapped, conflicts = mapped_issues(github.pages("/issues?state=all"), {t["id"] for t in tasks})
    missing = [task for task in tasks if task["id"] not in mapped and task["id"] not in conflicts]
    result = {"existing": len(mapped)}
    if conflicts:
        result["conflicts"] = sorted(conflicts)
    if dry_run:
        return {**result, "wouldCreate": [task["id"] for task in missing]}
    labels = {item["name"] for item in github.pages("/labels")}
    desired = {
        "status:in-progress": ("B197FC", "Trabalho em execução"),
        "status:blocked": ("E76F51", "Bloqueio explícito"),
        "release:blocker": ("D73A4A", "Impede a aprovação da release"),
        "readiness:required": ("0E8A16", "Parte do escopo obrigatório"),
        "readiness:optional": ("6E7781", "Evolução fora do aceite obrigatório"),
        "priority:P0": ("D73A4A", "Prioridade crítica"),
        "priority:P1": ("FBCA04", "Prioridade alta"),
        "priority:P2": ("A2EEEF", "Prioridade normal"),
    }
    for milestone in config["milestones"]:
        desired[f"phase:{milestone['id']}"] = ("7057FF", milestone["title"])
    for task in tasks:
        desired[f"area:{task['area']}"] = ("1D76DB", f"Área: {task['area']}")
        desired[f"kind:{task['kind']}"] = ("C5DEF5", f"Tipo: {task['kind']}")
    for name, (color, description) in desired.items():
        if name not in labels:
            github.request("POST", "/labels", {"name": name, "color": color, "description": description[:100]})
    existing_milestones = {item["title"]: item for item in github.pages("/milestones?state=all")}
    milestone_numbers = {}
    for milestone in config["milestones"]:
        title = f"{milestone['id']} · {milestone['title']}"
        if title not in existing_milestones:
            existing_milestones[title] = github.request(
                "POST", "/milestones", {"title": title, "description": milestone["objective"]}
            )
        milestone_numbers[milestone["id"]] = existing_milestones[title]["number"]
    created = []
    for task in missing:
        issue = github.request("POST", "/issues", {
            "title": f"[{task['id']}] {task['title']}",
            "body": task_issue_body(task, config),
            "labels": [
                f"phase:{task['phase']}", f"priority:{task['priority']}", f"area:{task['area']}",
                f"kind:{task['kind']}", "readiness:required" if task["required"] else "readiness:optional",
            ],
            "milestone": milestone_numbers[task["phase"]],
        })
        created.append({"id": task["id"], "number": issue["number"], "url": issue["html_url"]})
    return {**result, "created": created, "total": len(mapped) + len(created)}


def evidence_current(record, candidate, require_candidate=False):
    if record.get("status") != "passed":
        return False
    if require_candidate or record.get("artifactSha256"):
        return (
            bool(candidate.get("sha256"))
            and record.get("artifactSha256") == candidate.get("sha256")
            and record.get("commit") == candidate.get("commit")
        )
    return True


def make_status(config, tasks, evidence, snapshot):
    validate_project(config, tasks, evidence)
    issues = [i for i in snapshot.get("issues", []) if "pull_request" not in i]
    mapped, _ = mapped_issues(issues, {task["id"] for task in tasks})
    candidate = evidence.get("candidate", {})
    releases = [
        release for release in snapshot.get("releases", [])
        if not release.get("draft") and release.get("published_at")
        and any(asset.get("name", "").endswith(".iso") for asset in release.get("assets", []))
    ]
    releases.sort(key=lambda release: release.get("published_at") or "", reverse=True)
    candidate_release = next(
        (release for release in releases if release.get("html_url") == candidate.get("releaseUrl")), None
    ) if candidate.get("releaseUrl") else None
    task_records = evidence.get("taskEvidence", {})
    output_tasks = []
    for task in tasks:
        issue = mapped.get(task["id"])
        record = task_records.get(task["id"], {})
        labels = label_names(issue or {})
        closed = issue is not None and issue.get("state") == "closed"
        cancelled = closed and issue.get("state_reason") == "not_planned"
        complete = closed and not cancelled
        status = "todo"
        if cancelled:
            status = "cancelled"
        elif complete:
            needs_candidate = requires_candidate(task)
            status = "verified" if evidence_current(record, candidate, needs_candidate) else "awaiting_validation"
        elif "status:blocked" in labels:
            status = "blocked"
        elif "status:in-progress" in labels:
            status = "in_progress"
        output_tasks.append({
            **task,
            "status": status,
            "issueNumber": issue["number"] if issue else None,
            "issueUrl": issue["html_url"] if issue else config["project"]["issuesUrl"] + "?" + urlencode({"q": task["id"]}),
            "issueState": issue.get("state") if issue else None,
            "evidenceStatus": record.get("status", "pending"),
            "complete": complete,
        })
    by_id = {task["id"]: task for task in output_tasks}

    @cache
    def verified(task_id):
        task = by_id[task_id]
        return task["status"] == "verified" and all(verified(dep) for dep in task["dependencyIds"])

    for task in output_tasks:
        if task["status"] in {"todo", "verified"} and any(not verified(dep) for dep in task["dependencyIds"]):
            task["status"] = "blocked"
    known_numbers = {issue["number"] for issue in mapped.values()}
    extra_issues = [i for i in issues if i["number"] not in known_numbers]
    release_blockers = [
        i for i in issues if i.get("state") == "open"
        and label_names(i).intersection({"priority:P0", "release:blocker"})
    ]
    release_blocker_numbers = {issue["number"] for issue in release_blockers}
    extra_blockers = [issue for issue in extra_issues if issue["number"] in release_blocker_numbers]
    output_gates = []
    for gate in config["gates"]:
        record = evidence.get("gateEvidence", {}).get(gate["id"], {})
        gate_tasks = [by_id[item] for item in gate["taskIds"]]
        approved = bool(record) and evidence_current(record, candidate)
        if gate["id"] != "G1":
            approved = approved and bool(candidate.get("version")) and bool(candidate.get("sha256"))
            approved = approved and record.get("artifactSha256") == candidate.get("sha256")
            approved = approved and record.get("commit") == candidate.get("commit")
        if gate["id"] in {"G7", "G8"}:
            approved = approved and record.get("environment") == "hardware"
        if gate["id"] == "G3":
            approved = approved and record.get("environment") == "vm"
        if gate["id"] == "G6":
            approved = approved and candidate_release is not None
        if gate["id"] == "G8":
            approved = approved and record.get("durationDays", 0) >= 14
            approved = approved and record.get("successfulUpdateCycles", 0) >= 2
            approved = approved and record.get("ownerAccepted") is True
        status = "pending"
        if record.get("status") == "failed":
            status = "failed"
        elif any(task["status"] in {"blocked", "cancelled"} for task in gate_tasks):
            status = "blocked"
        if approved and all(task["status"] == "verified" for task in gate_tasks):
            status = "passed"
        if gate["id"] == "G6" and release_blockers:
            status = "blocked"
        output_gates.append({
            **gate, "status": status, "evidence": record.get("links", []),
            "evidenceSummary": record.get("summary"),
        })
    mandatory = [g for g in output_gates if g["required"]]
    passed = sum(g["status"] == "passed" for g in mandatory)
    milestones = []
    for milestone in config["milestones"]:
        members = [t for t in output_tasks if t["phase"] == milestone["id"]]
        milestones.append({
            **milestone, "total": len(members), "closed": sum(t["complete"] for t in members),
            "verified": sum(t["status"] == "verified" for t in members),
            "status": "verified" if members and all(t["status"] == "verified" for t in members) else "pending",
        })
    iso_paths = set(config.get("isoWorkflowFiles", []))
    runs = [r for r in snapshot.get("workflowRuns", []) if r.get("path") in iso_paths]
    runs.sort(key=lambda r: r.get("created_at", ""), reverse=True)
    latest_build = {"status": "unknown", "label": "Sem execução de build da ISO identificada", "url": None, "commit": None}
    if runs:
        run = runs[0]
        conclusion = run.get("conclusion")
        status = "pending" if run.get("status") != "completed" else "success" if conclusion == "success" else "failure"
        latest_build = {
            "status": status, "label": run.get("name", "Build da ISO"),
            "url": run.get("html_url"), "commit": run.get("head_sha"),
        }
    latest_release = {"status": "none", "name": None, "url": None}
    if releases:
        release = releases[0]
        latest_release = {"status": "available", "name": release.get("name") or release["tag_name"], "url": release["html_url"]}
    remaining = [
        task for task in output_tasks
        if task["required"] and task["status"] not in {"verified", "cancelled"}
        and (not task["complete"] or task["status"] == "awaiting_validation")
    ]
    remaining.sort(key=lambda t: (t["status"] == "blocked", t["priority"], t["id"]))
    next_task = remaining[0] if remaining else None
    synced = snapshot.get("syncStatus") == "live"
    ready = bool(mandatory) and passed == len(mandatory) and synced
    return {
        "schemaVersion": 1, "project": config["project"], "generatedAt": now(),
        "sync": {
            "status": snapshot.get("syncStatus", "unavailable"),
            "issueFetchedAt": snapshot.get("fetchedAt"), "source": "GitHub Issues",
            "errors": snapshot.get("errors", []),
        },
        "summary": {
            "totalTasks": len(output_tasks), "completedTasks": sum(t["complete"] for t in output_tasks),
            "verifiedTasks": sum(t["status"] == "verified" for t in output_tasks),
            "inProgressTasks": sum(t["status"] == "in_progress" for t in output_tasks),
            "blockedTasks": sum(t["status"] == "blocked" for t in output_tasks),
            "readinessPercent": round(100 * passed / len(mandatory)) if mandatory else 0,
            "readinessPassed": passed, "readinessTotal": len(mandatory),
            "additionalIssues": len(extra_issues), "additionalBlockers": len(extra_blockers),
            "releaseBlockers": len(release_blockers),
        },
        "readiness": {
            "status": "ready" if ready else "not_ready",
            "label": "Critérios do escopo validados" if ready else "Ainda não validado para sistema principal",
            "gates": output_gates, "candidate": candidate,
        },
        "milestones": milestones, "tasks": output_tasks, "documents": config["documents"],
        "latestBuild": latest_build, "latestRelease": latest_release,
        "nextAction": {
            "taskId": next_task["id"] if next_task else None,
            "title": next_task["title"] if next_task else "Revisar os critérios de liberação",
            "description": next_task["description"] if next_task else "Confirme evidências, escopo e sincronização antes da liberação.",
            "url": next_task["issueUrl"] if next_task else config["project"]["issuesUrl"],
        },
        "additionalIssues": [
            {"number": i["number"], "title": i["title"], "url": i["html_url"], "state": i["state"]}
            for i in extra_issues
        ],
    }


def collect_snapshot(config, github):
    issues = github.pages("/issues?state=all")
    releases = github.pages("/releases")
    runs = []
    for filename in config.get("isoWorkflowFiles", []):
        data = github.request("GET", f"/actions/workflows/{quote(Path(filename).name, safe='')}/runs?per_page=20")
        runs.extend(data.get("workflow_runs", []))
    return {"repository": github.repository, "fetchedAt": now(), "syncStatus": "live", "issues": issues, "releases": releases, "workflowRuns": runs}


def build_site(root, output, status):
    output = output.resolve()
    source = (root / "site").resolve()
    if output == root.resolve() or output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError("Diretório de saída precisa ser separado das fontes.")
    assets = ("app.js", "styles.css")
    for filename in ("index.html", *assets):
        if not (source / filename).is_file():
            raise ValueError(f"O site precisa conter {filename}.")
    output.mkdir(parents=True, exist_ok=True)
    for item in source.iterdir():
        if item.name == "data":
            continue
        target = output / item.name
        if item.is_dir():
            shutil.copytree(item, target, dirs_exist_ok=True)
        else:
            shutil.copy2(item, target)
    index = output / "index.html"
    # New HTML must never load an older cached interface after a Pages deployment.
    html = index.read_text(encoding="utf-8")
    for filename in assets:
        asset = output / filename
        digest = hashlib.sha256(asset.read_bytes()).hexdigest()[:12]
        versioned_name = f"{asset.stem}.{digest}{asset.suffix}"
        shutil.copy2(asset, output / versioned_name)
        html = html.replace(f"./{filename}", f"./{versioned_name}")
    index.write_text(html, encoding="utf-8")
    write_json(output / "data/status.json", status)
    (output / ".nojekyll").write_text("", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("validate")
    sync = commands.add_parser("sync")
    sync.add_argument("--dry-run", action="store_true")
    build = commands.add_parser("build")
    build.add_argument("--output", type=Path, default=Path("dist"))
    source = build.add_mutually_exclusive_group(required=True)
    source.add_argument("--github", action="store_true")
    source.add_argument("--snapshot", type=Path)
    source.add_argument("--offline", action="store_true")
    build.add_argument("--save-snapshot", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    config, tasks, evidence = load_project(root)
    validate_project(config, tasks, evidence)
    if args.command == "validate":
        print(f"Catálogo válido: {len(tasks)} tarefas, {len(config['gates'])} critérios de prontidão.")
        return 0
    github = GitHub(config["project"]["repository"], os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN"))
    if args.command == "sync":
        print(json.dumps(sync_issues(config, tasks, github, args.dry_run), ensure_ascii=False, indent=2))
        return 0
    if args.github:
        snapshot = collect_snapshot(config, github)
    elif args.snapshot:
        snapshot = read_json(args.snapshot)
        if snapshot.get("repository") != github.repository:
            raise ValueError("Snapshot pertence a outro repositório.")
        snapshot["syncStatus"] = "snapshot"
    else:
        snapshot = {
            "repository": github.repository, "syncStatus": "unavailable", "issues": [],
            "errors": ["Prévia local sem consulta ao GitHub; estados das issues não foram sincronizados."],
        }
    if args.save_snapshot:
        write_json(args.save_snapshot, snapshot)
    status = make_status(config, tasks, evidence, snapshot)
    build_site(root, args.output, status)
    print(f"Painel gerado em {args.output}; prontidão {status['summary']['readinessPassed']}/{status['summary']['readinessTotal']}.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, OSError, RuntimeError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        sys.exit(1)
