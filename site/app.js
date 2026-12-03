"use strict";

(() => {
  const DATA_URL = "./data/status.json";
  const REPOSITORY_PATH = "/personed/link-os";
  const STATUS_LABELS = {
    todo: "A fazer",
    in_progress: "Em andamento",
    blocked: "Bloqueada",
    awaiting_validation: "Aguardando validação",
    verified: "Validada",
    cancelled: "Cancelada",
  };
  const GATE_LABELS = {
    pending: "Sem evidência",
    passed: "Aprovado",
    failed: "Reprovado",
    blocked: "Bloqueado",
  };
  const PRIORITY_LABELS = { P0: "Essencial", P1: "Importante", P2: "Evolução" };
  const IMPLEMENTATION_LABELS = {
    awaiting_publication: "Aguardando auditoria",
    published_awaiting_audit: "Código publicado · aguardando auditoria",
    published: "Em validação",
    under_review: "Em validação",
    validated: "Validação em andamento",
  };
  const state = { data: null, milestones: new Map(), requestNumber: 0 };
  const $ = (id) => document.getElementById(id);

  function text(value, fallback = "") {
    return typeof value === "string" && value.trim() ? value.trim() : fallback;
  }

  function number(value, fallback = 0) {
    return Number.isFinite(value) && value >= 0 ? value : fallback;
  }

  function count(value) {
    return Math.floor(number(value));
  }

  function array(value) {
    return Array.isArray(value) ? value : [];
  }

  function normalize(value) {
    return String(value || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  }

  function element(tag, className, content) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (content !== undefined) node.textContent = String(content);
    return node;
  }

  function icon(name) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("class", "icon");
    svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    use.setAttribute("href", `#icon-${name}`);
    svg.append(use);
    return svg;
  }

  function safeUrl(value) {
    if (typeof value !== "string") return null;
    try {
      const url = new URL(value);
      if (url.protocol !== "https:" || url.username || url.password) return null;
      const path = url.pathname.toLowerCase();
      if (url.hostname === "github.com" && (path === REPOSITORY_PATH || path.startsWith(`${REPOSITORY_PATH}/`))) return url.href;
      if (url.hostname === "personed.github.io" && (path === "/link-os" || path.startsWith("/link-os/"))) return url.href;
    } catch (_) {
      return null;
    }
    return null;
  }

  function externalLink(label, value, className = "text-link") {
    const href = safeUrl(value);
    if (!href) return null;
    const link = element("a", className, label);
    link.href = href;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.append(element("span", "sr-only", " (abre em nova aba)"));
    return link;
  }

  function setLink(containerId, label, value, className) {
    const container = $(containerId);
    container.replaceChildren();
    const link = externalLink(label, value, className);
    if (link) container.append(link);
  }

  function dateLabel(value) {
    const date = typeof value === "string" ? new Date(value) : null;
    if (!date || !Number.isFinite(date.getTime())) return null;
    return new Intl.DateTimeFormat("pt-BR", {
      dateStyle: "medium", timeStyle: "short", timeZone: "America/Sao_Paulo",
    }).format(date);
  }

  function isCurrentSync(data) {
    const sync = data.sync || {};
    const fetchedAt = typeof sync.issueFetchedAt === "string" ? Date.parse(sync.issueFetchedAt) : NaN;
    const age = Date.now() - fetchedAt;
    return sync.status === "live" && Number.isFinite(fetchedAt) && age >= 0 && age <= 48 * 60 * 60 * 1000;
  }

  function badge(label, status) {
    const allowed = ["pending", "passed", "failed", "blocked", "in_progress", "todo", "cancelled", "awaiting_validation", "verified", "success", "failure", "unknown"];
    return element("span", `status-badge status-${allowed.includes(status) ? status : "unknown"}`, label);
  }

  function renderSync(data) {
    const sync = data.sync || {};
    const fetched = dateLabel(sync.issueFetchedAt);
    const generated = dateLabel(data.generatedAt);
    const stamp = fetched || generated;
    const notice = $("data-status");
    notice.replaceChildren();
    notice.className = "data-notice";
    const referenceDate = new Date(sync.issueFetchedAt || data.generatedAt || "");
    const stale = Number.isFinite(referenceDate.getTime()) && Date.now() - referenceDate.getTime() > 48 * 60 * 60 * 1000;
    if (isCurrentSync(data)) {
      notice.classList.add("is-healthy");
      notice.append(element("span", "", "Dados sincronizados com o GitHub."));
    } else if (sync.status === "unavailable") {
      notice.classList.add("is-error");
      notice.append(element("span", "", "A sincronização com o GitHub está indisponível. Os dados abaixo podem representar apenas o planejamento registrado."));
    } else if (stale) {
      notice.classList.add("is-stale");
      notice.append(element("span", "", "Este retrato tem mais de 48 horas. Consulte as issues para mudanças mais recentes."));
    } else {
      notice.append(element("span", "", "Retrato do planejamento. A sincronização das issues ainda precisa ser confirmada."));
    }
    const sourceLink = externalLink("Consultar issues", data.project?.issuesUrl || "https://github.com/Personed/Link-OS/issues");
    if (!notice.classList.contains("is-healthy") && sourceLink) notice.append(sourceLink);
    $("sync-short").textContent = stamp ? `Dados de ${stamp}` : "Sincronização não confirmada";
    $("footer-sync").textContent = stamp ? `Atualizado em ${stamp} · horário de Brasília` : "Sem registro de sincronização · consulte o GitHub.";
  }

  function renderSummary(data) {
    const summary = data.summary || {};
    const readiness = data.readiness || {};
    const project = data.project || {};
    const total = count(summary.totalTasks);
    const passed = count(summary.readinessPassed);
    const gates = count(summary.readinessTotal);
    const percent = Math.min(100, number(summary.readinessPercent));
    const status = $("project-status");
    const completeRecord = gates > 0 && passed === gates;
    const currentSync = isCurrentSync(data);
    const needsRefresh = completeRecord && !currentSync;
    const isReady = readiness.status === "ready" && completeRecord && currentSync;
    status.textContent = isReady ? "Critérios de uso principal atendidos" : needsRefresh ? "Prontidão precisa de atualização" : IMPLEMENTATION_LABELS[project.implementationStatus] || "Em validação";
    status.className = `status-badge ${isReady ? "status-passed" : "status-pending"}`;
    $("project-description").textContent = text(project.description, "Cada etapa aproxima o Link OS de uma ISO pronta para ser seu sistema principal. Aqui, progresso vem acompanhado de evidência.");
    $("implementation-note").textContent = project.implementationStatus === "awaiting_publication"
      ? "Entrega do Codex relatada; publicação e auditoria ainda pendentes."
      : project.implementationStatus === "published_awaiting_audit"
        ? "Código disponível no repositório; a auditoria da implementação ainda está pendente."
        : "O estado do projeto é acompanhado por issues e evidências versionadas.";
    $("readiness-percentage").textContent = gates ? `${Math.round(percent)}%` : "—";
    $("readiness-caption").textContent = needsRefresh ? "registro anterior" : "comprovado";
    $("readiness-count").textContent = needsRefresh
      ? `${passed} de ${gates} critérios aprovados no último registro. Atualize a sincronização para confirmar a prontidão.`
      : gates ? `${passed} de ${gates} critérios obrigatórios aprovados` : "Critérios ainda não definidos";
    $("readiness-ring").style.setProperty("--progress", `${percent * 3.6}deg`);
    $("readiness-ring").classList.toggle("is-historical", needsRefresh);
    $("readiness-ring").setAttribute("aria-label", needsRefresh
      ? `Registro anterior: ${Math.round(percent)} por cento. ${passed} de ${gates} critérios aprovados. Atualize a sincronização antes de confirmar a prontidão.`
      : gates ? `Prontidão comprovada: ${Math.round(percent)} por cento. ${passed} de ${gates} critérios obrigatórios aprovados.` : "Prontidão não aferida: faltam critérios definidos.");
    $("metric-completed").textContent = count(summary.completedTasks);
    $("metric-total").textContent = `de ${total}`;
    $("metric-verified").textContent = count(summary.verifiedTasks);
    $("metric-progress").textContent = count(summary.inProgressTasks);
    $("metric-blocked").textContent = count(summary.blockedTasks);
    $("nav-task-count").textContent = total;
    $("gate-summary").textContent = needsRefresh ? `${passed} aprovados no último registro · atualizar dados` : gates ? `${passed} aprovados · ${Math.max(0, gates - passed)} pendentes` : "Aguardando critérios";
    const releaseBlockers = count(summary.releaseBlockers ?? summary.additionalBlockers);
    const blockersNotice = $("release-blockers-notice");
    blockersNotice.hidden = releaseBlockers === 0;
    const blockerScope = Number.isFinite(summary.releaseBlockers)
      ? "A contagem inclui todas as issues com priority:P0 ou release:blocker, dentro e fora do catálogo."
      : "A contagem disponível cobre as issues fora do catálogo com priority:P0 ou release:blocker.";
    blockersNotice.textContent = `${releaseBlockers} ${releaseBlockers === 1 ? "issue aberta impede" : "issues abertas impedem"} a aprovação da release. ${blockerScope}`;
    const next = data.nextAction || {};
    $("next-task-id").textContent = text(next.taskId);
    $("next-action-title").textContent = text(next.title, "Nenhum próximo passo definido");
    $("next-action-description").textContent = text(next.description, "Consulte as tarefas e os critérios pendentes para definir a próxima entrega.");
    setLink("next-action-link", "Abrir tarefa", next.url, "button button-primary");
  }

  function renderArtifacts(data) {
    const build = data.latestBuild || {};
    const buildLabels = { unknown: "Não aferido", success: "Concluído", failure: "Falhou", pending: "Em execução" };
    const buildStatus = Object.hasOwn(buildLabels, build.status) ? build.status : "unknown";
    $("build-status").textContent = text(build.label, "Nenhum build da ISO verificado");
    $("build-badge").textContent = buildLabels[buildStatus];
    $("build-badge").className = `status-badge status-${buildStatus}`;
    setLink("build-link", "Ver execução do build", build.url);
    const release = data.latestRelease || {};
    $("release-status").textContent = release.status === "available" ? text(release.name, "Release disponível para consulta") : "Nenhuma ISO publicada";
    setLink("release-link", "Consultar release e artefatos", release.status === "available" ? release.url : null);
    renderCandidate(data.readiness?.candidate);
  }

  function renderCandidate(candidate) {
    const container = $("candidate-details");
    container.replaceChildren();
    const version = text(candidate?.version);
    const commit = text(candidate?.commit);
    const sha256 = text(candidate?.sha256);
    const releaseLink = externalLink("Consultar release da candidata", candidate?.releaseUrl);
    if (!version && !commit && !sha256 && !releaseLink) {
      container.append(element("p", "candidate-empty", "Sem candidata definida. Versão, commit e SHA-256 serão exibidos quando uma ISO for vinculada à avaliação."));
      return;
    }
    const fields = element("dl", "candidate-fields");
    fields.append(element("dt", "", "Versão"), element("dd", "", version || "Não informada"));
    const commitField = element("dd", "candidate-commit");
    const commitValue = element("code", "candidate-code", commit ? commit.slice(0, 12) : "Não informado");
    if (commit) commitValue.title = commit;
    commitField.append(commitValue);
    const copyStatus = element("p", "candidate-copy-status");
    copyStatus.setAttribute("role", "status");
    copyStatus.setAttribute("aria-live", "polite");
    if (commit) {
      const copyButton = element("button", "text-button candidate-copy", "Copiar");
      copyButton.type = "button";
      copyButton.setAttribute("aria-label", "Copiar o identificador completo do commit da candidata");
      copyButton.addEventListener("click", async () => {
        try {
          if (!navigator.clipboard?.writeText) throw new Error("Clipboard unavailable");
          await navigator.clipboard.writeText(commit);
          copyStatus.textContent = "Commit completo copiado.";
        } catch (_) {
          commitValue.textContent = commit;
          copyStatus.textContent = "Selecione o commit completo acima para copiar. A cópia automática não está disponível neste navegador.";
        }
      });
      commitField.append(copyButton);
    }
    const checksumField = element("dd", "candidate-checksum");
    checksumField.append(element("code", "candidate-code", sha256 || "Não informado"));
    fields.append(element("dt", "", "Commit"), commitField, element("dt", "", "SHA-256"), checksumField);
    container.append(fields, copyStatus);
    if (releaseLink) container.append(releaseLink);
  }

  function renderMilestones(data) {
    const container = $("milestones");
    const select = $("filter-phase");
    container.replaceChildren();
    select.replaceChildren(element("option", "", "Todas as etapas"));
    select.firstElementChild.value = "";
    const milestones = array(data.milestones).slice().sort((a, b) => number(a.order) - number(b.order));
    state.milestones = new Map(milestones.map((item) => [text(item.id), item]));
    const nextPhase = array(data.tasks).find((task) => task.id === data.nextAction?.taskId)?.phase;
    const labels = { pending: "Planejada", todo: "Planejada", in_progress: "Em andamento", active: "Em andamento", blocked: "Bloqueada", completed: "Entregue", passed: "Validada", verified: "Validada", optional: "Evolução futura" };
    for (const milestone of milestones) {
      const id = text(milestone.id);
      const title = text(milestone.title, "Etapa sem título");
      const card = element("article", `milestone${id === nextPhase ? " is-current" : ""}`);
      const top = element("div", "milestone-top");
      top.append(element("span", "milestone-id", id), element("span", "milestone-state", labels[milestone.status] || (id === "M7" ? "Evolução futura" : "Planejada")));
      card.append(top, element("h3", "", title), element("p", "", text(milestone.objective)));
      const bottom = element("div", "milestone-bottom");
      const total = count(milestone.total);
      const closed = Math.min(total, count(milestone.closed));
      const verified = Math.min(total, count(milestone.verified));
      const progressText = element("div", "milestone-count");
      progressText.append(element("span", "", "Tarefas entregues"), element("span", "", `${closed}/${total}`));
      const track = element("div", "progress-track");
      track.setAttribute("role", "img");
      track.setAttribute("aria-label", `${closed} de ${total} tarefas entregues; ${verified} com evidência.`);
      const fill = element("span", "progress-fill");
      fill.style.width = `${total ? (closed / total) * 100 : 0}%`;
      track.append(fill);
      const button = element("button", "milestone-button", "Ver tarefas da etapa");
      button.type = "button";
      button.addEventListener("click", () => focusTasks({ phase: id }));
      bottom.append(progressText, track, button);
      card.append(bottom);
      container.append(card);
      const option = element("option", "", `${id} · ${title}`);
      option.value = id;
      select.append(option);
    }
    if (!milestones.length) container.append(element("p", "loading-placeholder", "O roadmap ainda não possui etapas publicadas."));
  }

  function renderGates(data) {
    const container = $("gates");
    container.replaceChildren();
    for (const gate of array(data.readiness?.gates)) {
      const status = Object.hasOwn(GATE_LABELS, gate.status) ? gate.status : "pending";
      const details = element("details", "gate");
      const summary = element("summary");
      const gateIcon = element("span", `gate-icon is-${status}`);
      gateIcon.append(icon(status === "passed" ? "check" : status === "failed" || status === "blocked" ? "alert" : "circle"));
      summary.append(gateIcon, element("span", "gate-title", text(gate.title, "Critério de validação")), element("span", `gate-status is-${status}`, GATE_LABELS[status]));
      const body = element("div", "gate-body");
      body.append(element("p", "", text(gate.description, "Consulte as tarefas relacionadas e registre a evidência no repositório.")));
      const releaseBlockers = count(data.summary?.releaseBlockers ?? data.summary?.additionalBlockers);
      const additionalBlockers = count(data.summary?.additionalBlockers);
      if (gate.id === "G6" && releaseBlockers) {
        const note = element("p", "additional-gate-note", `${releaseBlockers} ${releaseBlockers === 1 ? "issue aberta impede" : "issues abertas impedem"} a aprovação deste critério. `);
        const issueLink = externalLink("Revisar no GitHub", data.project?.issuesUrl || "https://github.com/Personed/Link-OS/issues");
        if (issueLink) note.append(issueLink);
        body.append(note);
        if (additionalBlockers && array(data.additionalIssues).length) {
          const extraNote = element("p", "additional-gate-note", `${additionalBlockers} ${additionalBlockers === 1 ? "desses impedimentos está" : "desses impedimentos estão"} fora do catálogo. `);
          const extraLink = element("a", "text-link", "Revisar issues adicionais");
          extraLink.href = "#additional-issues-section";
          extraNote.append(extraLink);
          body.append(extraNote);
        }
      }
      const taskIds = array(gate.taskIds);
      if (taskIds.length) {
        const tasks = element("div", "gate-tasks");
        for (const taskId of taskIds) {
          const button = element("button", "gate-task", text(taskId));
          button.type = "button";
          button.setAttribute("aria-label", `Filtrar tarefa ${taskId}`);
          button.addEventListener("click", () => focusTasks({ query: String(taskId) }));
          tasks.append(button);
        }
        body.append(tasks);
      }
      const evidence = array(gate.evidence);
      if (evidence.length) {
        const list = element("ul", "evidence-list");
        for (const entry of evidence) {
          const item = element("li");
          const label = typeof entry === "string" ? entry : text(entry.title || entry.label || entry.summary, "Evidência registrada");
          const url = typeof entry === "string" ? entry : entry.url;
          item.append(externalLink(label, url) || element("span", "", label));
          list.append(item);
        }
        body.append(list);
      } else {
        body.append(element("p", "small-note", "Nenhuma evidência de aprovação registrada neste retrato."));
      }
      details.append(summary, body);
      container.append(details);
    }
    if (!container.children.length) container.append(element("p", "loading-placeholder", "Os critérios de prontidão ainda não foram definidos."));
    const hardware = data.project?.hardware || {};
    $("hardware-scope").textContent = text(hardware.testingScope, "O ambiente de validação ainda precisa ser definido.");
    const specs = $("hardware-specs");
    specs.replaceChildren();
    for (const value of [hardware.cpu, hardware.ram, hardware.gpu]) {
      if (text(value)) specs.append(element("span", "", value));
    }
  }

  function taskRow(task) {
    const status = Object.hasOwn(STATUS_LABELS, task.status) ? task.status : "todo";
    const priority = Object.hasOwn(PRIORITY_LABELS, task.priority) ? task.priority : "P2";
    const row = element("details", "task-row");
    const summary = element("summary");
    const titleCell = element("div", "task-title-cell");
    const disclosure = element("span", "task-disclosure");
    disclosure.setAttribute("aria-hidden", "true");
    const titleContent = element("div");
    titleContent.append(element("div", "task-title", text(task.title, "Tarefa sem título")));
    const subline = element("div", "task-subline");
    subline.append(element("span", "task-id", text(task.id)));
    if (Number.isInteger(task.issueNumber) && task.issueNumber > 0) {
      subline.append(element("span", "separator", "·"), element("span", "", `Issue #${task.issueNumber}`));
    } else {
      subline.append(element("span", "separator", "·"), element("span", "", "Aguardando vínculo com issue"));
    }
    subline.append(element("span", "separator", "·"), element("span", "", task.required ? "Escopo principal" : "Evolução futura"));
    titleContent.append(subline);
    titleCell.append(disclosure, titleContent);
    const phase = element("span", "task-phase", text(task.phase, "—"));
    phase.title = text(state.milestones.get(task.phase)?.title);
    const priorityCell = element("span", "task-priority-cell");
    const priorityBadge = element("span", `priority-badge priority-${priority}`, priority);
    priorityBadge.title = PRIORITY_LABELS[priority];
    priorityCell.append(priorityBadge);
    const statusCell = element("span", "task-status-cell");
    statusCell.append(badge(STATUS_LABELS[status], status));
    summary.append(titleCell, phase, priorityCell, statusCell);
    const details = element("div", "task-details");
    const acceptance = array(task.acceptance);
    if (acceptance.length) {
      details.append(element("h4", "", "Critérios de aceite"));
      const list = element("ul", "acceptance-list");
      for (const criterion of acceptance) list.append(element("li", "", typeof criterion === "string" ? criterion : text(criterion.text || criterion.title)));
      details.append(list);
    }
    const meta = element("div", "task-detail-meta");
    const phaseMeta = element("span", "", "Etapa: ");
    phaseMeta.append(element("strong", "", `${text(task.phase)} · ${text(state.milestones.get(task.phase)?.title, "Não definida")}`));
    meta.append(phaseMeta);
    const dependencies = array(task.dependencyIds);
    if (dependencies.length) {
      const dependencyMeta = element("span", "", "Depende de: ");
      dependencyMeta.append(element("strong", "", dependencies.join(", ")));
      meta.append(dependencyMeta);
    }
    details.append(meta);
    const issue = externalLink("Abrir tarefa no GitHub", task.issueUrl, "button button-secondary");
    if (issue) details.append(issue);
    else details.append(element("p", "small-note", "Esta tarefa ainda não possui uma issue vinculada neste retrato."));
    row.append(summary, details);
    return row;
  }

  function renderTasks() {
    if (!state.data) return;
    const query = normalize($("task-search").value.trim());
    const phase = $("filter-phase").value;
    const status = $("filter-status").value;
    const priority = $("filter-priority").value;
    const tasks = array(state.data.tasks);
    const filtered = tasks.filter((task) => {
      const search = normalize([task.id, task.title, task.phase, state.milestones.get(task.phase)?.title, task.issueNumber ? `#${task.issueNumber}` : ""].join(" "));
      return (!query || search.includes(query)) && (!phase || task.phase === phase) && (!status || task.status === status) && (!priority || task.priority === priority);
    });
    const fragment = document.createDocumentFragment();
    for (const task of filtered) fragment.append(taskRow(task));
    $("task-list").replaceChildren(fragment);
    $("task-empty").hidden = filtered.length > 0;
    $("task-result-count").textContent = `Exibindo ${filtered.length} de ${tasks.length} ${tasks.length === 1 ? "tarefa" : "tarefas"} do catálogo`;
    $("reset-filters").disabled = !(query || phase || status || priority || $("additional-filter-state").value);
    renderAdditionalIssues(query);
  }

  function renderAdditionalIssues(query) {
    const issues = array(state.data.additionalIssues).filter((issue) => issue && typeof issue === "object");
    const section = $("additional-issues-section");
    const container = $("additional-issues-list");
    container.replaceChildren();
    section.hidden = issues.length === 0;
    if (!issues.length) return;
    const open = issues.filter((issue) => issue.state === "open").length;
    const closed = issues.filter((issue) => issue.state === "closed").length;
    $("additional-issues-summary").textContent = `${issues.length} ${issues.length === 1 ? "issue" : "issues"} além das tarefas do roadmap · ${open} ${open === 1 ? "aberta" : "abertas"} · ${closed} ${closed === 1 ? "encerrada" : "encerradas"}`;
    const blockers = count(state.data.summary?.additionalBlockers);
    $("additional-blockers-note").hidden = blockers === 0;
    $("additional-blockers-note").textContent = `${blockers} ${blockers === 1 ? "issue adicional aberta está marcada" : "issues adicionais abertas estão marcadas"} com priority:P0 ou release:blocker. ${blockers === 1 ? "Esse bloqueio impede" : "Esses bloqueios impedem"} a aprovação da release; revise os detalhes nas issues do GitHub.`;
    const selectedState = $("additional-filter-state").value;
    const filtered = issues.filter((issue) => {
      const search = normalize(`${issue.title || ""} #${issue.number || ""}`);
      return (!query || search.includes(query)) && (!selectedState || issue.state === selectedState);
    });
    for (const issue of filtered) {
      const row = element("li", "additional-issue");
      const main = element("div");
      const title = text(issue.title, "Issue sem título");
      main.append(externalLink(title, issue.url, "additional-issue-title") || element("span", "additional-issue-title", title));
      main.append(element("span", "additional-issue-number", Number.isInteger(issue.number) && issue.number > 0 ? `Issue #${issue.number}` : "Número não informado"));
      const stateLabel = issue.state === "open" ? "Aberta" : issue.state === "closed" ? "Encerrada" : "Não aferida";
      row.append(main, badge(stateLabel, issue.state === "open" ? "pending" : "unknown"));
      container.append(row);
    }
    $("additional-result-count").textContent = `Exibindo ${filtered.length} de ${issues.length} ${issues.length === 1 ? "issue adicional" : "issues adicionais"}`;
    $("additional-issues-empty").hidden = filtered.length > 0;
  }

  function focusTasks({ phase = "", query = "" } = {}) {
    $("task-search").value = query;
    $("filter-phase").value = phase;
    $("filter-status").value = "";
    $("filter-priority").value = "";
    $("additional-filter-state").value = "";
    renderTasks();
    $("tarefas").scrollIntoView({ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
    $("task-search").focus({ preventScroll: true });
  }

  function renderDocuments(data) {
    const container = $("documents");
    container.replaceChildren();
    for (const document of array(data.documents)) {
      const link = externalLink("", document.url, "document-card");
      const card = link || element("article", "document-card");
      card.replaceChildren();
      card.append(icon("documents"), element("h3", "", text(document.title, "Documento")), element("p", "", text(document.description)));
      const callToAction = element("span", "", link ? "Ler no GitHub" : "Link ainda indisponível");
      if (link) callToAction.append(element("span", "sr-only", " (abre em nova aba)"));
      card.append(callToAction);
      container.append(card);
    }
    if (!container.children.length) container.append(element("p", "loading-placeholder", "Nenhum documento foi vinculado a este retrato."));
  }

  function validateData(data) {
    if (!data || typeof data !== "object" || data.schemaVersion !== 1 || !Array.isArray(data.tasks) || !Array.isArray(data.milestones) || !Array.isArray(data.readiness?.gates)) {
      throw new Error("O arquivo de acompanhamento usa um formato incompatível.");
    }
    if (text(data.project?.repository).toLowerCase() !== "personed/link-os") throw new Error("O arquivo de acompanhamento pertence a outro projeto.");
    return data;
  }

  async function loadData() {
    const requestNumber = ++state.requestNumber;
    const notice = $("data-status");
    notice.className = "data-notice";
    notice.replaceChildren(element("span", "", "Consultando o último retrato do projeto…"));
    try {
      const response = await fetch(DATA_URL, { cache: "no-cache", credentials: "omit" });
      if (!response.ok) throw new Error(`O arquivo de acompanhamento não está disponível (HTTP ${response.status}).`);
      const data = validateData(await response.json());
      if (requestNumber !== state.requestNumber) return;
      state.data = data;
      renderSync(data);
      renderSummary(data);
      renderArtifacts(data);
      renderMilestones(data);
      renderGates(data);
      renderTasks();
      renderDocuments(data);
    } catch (error) {
      if (requestNumber !== state.requestNumber) return;
      notice.className = "data-notice is-error";
      notice.replaceChildren(element("span", "", `${error.message || "Não foi possível carregar os dados do projeto."} Consulte as issues ou tente novamente.`));
      const retry = element("button", "retry-button", "Tentar novamente");
      retry.type = "button";
      retry.addEventListener("click", loadData);
      notice.append(retry);
      $("sync-short").textContent = "Dados indisponíveis";
      $("footer-sync").textContent = "Sincronização indisponível. Consulte a fonte no GitHub.";
      if (!state.data) {
        $("project-status").textContent = "Prontidão não aferida";
        $("task-result-count").textContent = "Lista indisponível; acesse as issues no GitHub.";
        $("next-action-title").textContent = "Consulte o estado no GitHub";
        $("next-action-description").textContent = "Os dados do painel não puderam ser carregados. A lista de issues continua sendo a fonte das tarefas.";
        setLink("next-action-link", "Abrir issues", "https://github.com/Personed/Link-OS/issues", "button button-primary");
      }
    }
  }

  $("task-filters").addEventListener("submit", (event) => event.preventDefault());
  $("task-search").addEventListener("input", renderTasks);
  for (const id of ["filter-phase", "filter-status", "filter-priority"]) $(id).addEventListener("change", renderTasks);
  $("additional-filter-state").addEventListener("change", renderTasks);
  $("reset-filters").addEventListener("click", () => {
    $("task-filters").reset();
    $("additional-filter-state").value = "";
    renderTasks();
    $("task-search").focus();
  });

  const navLinks = Array.from(document.querySelectorAll(".nav-link"));
  const trackedSections = navLinks.map((link) => document.querySelector(link.getAttribute("href"))).filter(Boolean);
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        for (const link of navLinks) {
          const active = link.getAttribute("href") === `#${entry.target.id}`;
          link.classList.toggle("is-active", active);
          if (active) link.setAttribute("aria-current", "location");
          else link.removeAttribute("aria-current");
        }
      }
    }, { rootMargin: "-10% 0px -65% 0px", threshold: 0 });
    for (const section of trackedSections) observer.observe(section);
  }

  loadData();
})();
