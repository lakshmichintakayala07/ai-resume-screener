/**
 * ResuMatch AI — Frontend SPA Logic
 * Handles authentication, drag-and-drop upload with progress, resume analysis,
 * recommendations + skill gap analysis, job search/filters, job modal, and 3 Chart.js visuals.
 */

let currentUser = null;
let myResumes = [];
let currentResumeId = null;
let selectedFile = null;
let authMode = "login";
let lastRecommendations = [];

let skillsChartInstance = null;
let jobMatchesChartInstance = null;
let skillGapChartInstance = null;

document.addEventListener("DOMContentLoaded", async () => {
    setupDragAndDrop();
    setupFileInput();
    await hydrateAuth();
    loadSampleResumes();
    executeJobSearch();
});

function escapeHtml(str) {
    return String(str ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

function showToast(message, type = "info") {
    const container = document.getElementById("toast-container");
    if (!container) return;
    const colors = {
        success: "bg-emerald-900/95 border-emerald-500/50 text-emerald-100",
        error: "bg-red-900/95 border-red-500/50 text-red-100",
        warning: "bg-amber-900/95 border-amber-500/50 text-amber-100",
        info: "bg-slate-800/95 border-indigo-500/50 text-slate-100",
    };
    const toast = document.createElement("div");
    toast.className = `pointer-events-auto border rounded-xl px-4 py-3 text-xs shadow-xl animate-fade-in ${colors[type] || colors.info}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 4500);
}

function toggleMobileMenu() {
    document.getElementById("mobile-menu")?.classList.toggle("hidden");
}

function showView(viewId) {
    const views = ["landing", "upload", "analysis", "recommendations", "jobs", "dashboard"];
    views.forEach((v) => {
        const el = document.getElementById(`view-${v}`);
        const navBtn = document.getElementById(`nav-${v}`);
        if (el) {
            if (v === viewId) {
                el.classList.remove("hidden");
                el.classList.add("animate-fade-in");
            } else {
                el.classList.add("hidden");
            }
        }
        if (navBtn) navBtn.classList.toggle("active", v === viewId);
    });
    window.scrollTo({ top: 0, behavior: "smooth" });

    updateAuthNotices();
    if (viewId === "analysis") loadResumeAnalysisView();
    if (viewId === "recommendations") loadRecommendationsView();
    if (viewId === "dashboard") loadDashboardView();
}

// ================= AUTHENTICATION =================

async function hydrateAuth() {
    const token = getToken();
    if (token) {
        try {
            currentUser = await API.me();
            await refreshMyResumes();
        } catch {
            clearSession();
            currentUser = null;
            myResumes = [];
            currentResumeId = null;
        }
    }
    renderAuthHeader();
    updateAuthNotices();
}

function renderAuthHeader() {
    const sec = document.getElementById("auth-section");
    if (!sec) return;
    if (currentUser) {
        sec.innerHTML = `
            <div class="flex items-center gap-2">
                <span class="hidden sm:inline-flex items-center gap-1.5 text-xs bg-slate-800 border border-slate-700 px-3 py-1.5 rounded-lg text-slate-200">
                    <i class="fa-solid fa-user text-indigo-400"></i> ${escapeHtml(currentUser.name)}
                </span>
                <button onclick="handleLogout()" class="px-3 py-1.5 text-xs font-medium bg-slate-800 hover:bg-red-500/20 text-slate-200 hover:text-red-300 border border-slate-700 hover:border-red-500/40 rounded-lg transition">
                    <i class="fa-solid fa-right-from-bracket mr-1"></i>Logout
                </button>
            </div>
        `;
    } else {
        sec.innerHTML = `
            <button onclick="openAuthModal('login')" class="px-4 py-2 text-xs sm:text-sm font-medium bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white rounded-lg shadow transition flex items-center gap-1.5">
                <i class="fa-solid fa-right-to-bracket"></i> Login / Register
            </button>
        `;
    }
}

function updateAuthNotices() {
    const notice = document.getElementById("upload-auth-notice");
    if (notice) notice.classList.toggle("hidden", Boolean(currentUser));
}

function openAuthModal(mode = "login") {
    switchAuthTab(mode);
    document.getElementById("auth-error").classList.add("hidden");
    document.getElementById("auth-modal").classList.remove("hidden");
}

function closeAuthModal() {
    document.getElementById("auth-modal").classList.add("hidden");
}

function switchAuthTab(mode) {
    authMode = mode;
    const isReg = mode === "register";
    document.getElementById("auth-modal-title").textContent = isReg ? "Create Account" : "Login";
    document.getElementById("auth-submit-btn").textContent = isReg ? "Create Account" : "Login";
    document.getElementById("auth-name-wrap").classList.toggle("hidden", !isReg);
    document.getElementById("auth-name").required = isReg;
    document.getElementById("tab-login").className = `flex-1 py-1.5 rounded-lg font-medium ${!isReg ? "bg-indigo-600 text-white" : "text-slate-300"}`;
    document.getElementById("tab-register").className = `flex-1 py-1.5 rounded-lg font-medium ${isReg ? "bg-indigo-600 text-white" : "text-slate-300"}`;
    document.getElementById("auth-error").classList.add("hidden");
}

function fillDemoCredentials() {
    switchAuthTab("login");
    document.getElementById("auth-email").value = "demo@example.com";
    document.getElementById("auth-password").value = "DemoPass@123";
}

async function submitAuthForm(e) {
    e.preventDefault();
    const errBox = document.getElementById("auth-error");
    errBox.classList.add("hidden");
    const email = document.getElementById("auth-email").value.trim();
    const password = document.getElementById("auth-password").value;
    const name = document.getElementById("auth-name").value.trim();
    const btn = document.getElementById("auth-submit-btn");

    btn.disabled = true;
    try {
        const res = authMode === "register"
            ? await API.register(name, email, password)
            : await API.login(email, password);
        saveSession(res.access_token, res.user);
        currentUser = res.user;
        await refreshMyResumes();
        renderAuthHeader();
        updateAuthNotices();
        closeAuthModal();
        showToast(`Welcome, ${currentUser.name}!`, "success");
    } catch (err) {
        errBox.textContent = err.message;
        errBox.classList.remove("hidden");
    } finally {
        btn.disabled = false;
    }
}

async function handleLogout() {
    try {
        await API.logout();
    } catch {
        // Proceed with local clear even if token already expired
    }
    clearSession();
    currentUser = null;
    myResumes = [];
    currentResumeId = null;
    renderAuthHeader();
    updateAuthNotices();
    showToast("You have been logged out.", "info");
    showView("landing");
}

async function refreshMyResumes() {
    if (!currentUser) {
        myResumes = [];
        currentResumeId = null;
        return;
    }
    myResumes = await API.listMyResumes();
    if (myResumes.length > 0 && !myResumes.some((r) => r.id === currentResumeId)) {
        currentResumeId = myResumes[0].id;
    } else if (myResumes.length === 0) {
        currentResumeId = null;
    }
    renderResumeSwitchers();
}

function renderResumeSwitchers() {
    const ids = ["resume-switcher-analysis", "resume-switcher-rec", "resume-switcher-dash"];
    const html = myResumes
        .map((r) => `<option value="${r.id}" ${r.id === currentResumeId ? "selected" : ""}>#${r.id} ${escapeHtml(r.filename)} (${Math.round(r.resume_score)}/100)</option>`)
        .join("");
    ids.forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.innerHTML = html;
    });
}

function switchActiveResume(idVal) {
    currentResumeId = Number(idVal);
    renderResumeSwitchers();
    const activeSection = ["analysis", "recommendations", "dashboard"].find(
        (v) => !document.getElementById(`view-${v}`).classList.contains("hidden")
    );
    if (activeSection === "analysis") loadResumeAnalysisView();
    if (activeSection === "recommendations") loadRecommendationsView();
    if (activeSection === "dashboard") loadDashboardView();
}

// ================= UPLOAD & SAMPLES =================

function setupDragAndDrop() {
    const dropZone = document.getElementById("drop-zone");
    if (!dropZone) return;
    ["dragenter", "dragover", "dragleave", "drop"].forEach((ev) =>
        dropZone.addEventListener(ev, (e) => { e.preventDefault(); e.stopPropagation(); })
    );
    ["dragenter", "dragover"].forEach((ev) =>
        dropZone.addEventListener(ev, () => dropZone.classList.add("border-indigo-500", "bg-slate-800/50"))
    );
    ["dragleave", "drop"].forEach((ev) =>
        dropZone.addEventListener(ev, () => dropZone.classList.remove("border-indigo-500", "bg-slate-800/50"))
    );
    dropZone.addEventListener("drop", (e) => {
        if (e.dataTransfer.files.length > 0) handleFileSelected(e.dataTransfer.files[0]);
    });
}

function setupFileInput() {
    document.getElementById("resume-file-input")?.addEventListener("change", (e) => {
        if (e.target.files.length > 0) handleFileSelected(e.target.files[0]);
    });
}

function showUploadError(msg) {
    const box = document.getElementById("upload-error-box");
    const txt = document.getElementById("upload-error-text");
    txt.textContent = msg;
    box.classList.remove("hidden");
}

function clearUploadError() {
    document.getElementById("upload-error-box")?.classList.add("hidden");
}

function handleFileSelected(file) {
    clearUploadError();
    const lower = file.name.toLowerCase();
    if (!lower.endsWith(".pdf") && !lower.endsWith(".docx")) {
        showUploadError("Unsupported file format. Please select a PDF (.pdf) or Word (.docx) file.");
        return;
    }
    if (file.size === 0) {
        showUploadError("The selected file is empty (0 bytes).");
        return;
    }
    if (file.size > 10 * 1024 * 1024) {
        showUploadError("File exceeds the 10 MB upload limit.");
        return;
    }

    selectedFile = file;
    document.getElementById("file-name").textContent = file.name;
    document.getElementById("file-size").textContent =
        file.size >= 1024 * 1024
            ? `${(file.size / (1024 * 1024)).toFixed(2)} MB`
            : `${Math.max(1, Math.round(file.size / 1024))} KB`;
    const icon = document.getElementById("file-icon");
    icon.className = lower.endsWith(".docx")
        ? "fa-solid fa-file-word text-blue-400 text-2xl shrink-0"
        : "fa-solid fa-file-pdf text-indigo-400 text-2xl shrink-0";

    document.getElementById("file-info").classList.remove("hidden");
    document.getElementById("upload-action").classList.remove("hidden");
}

function removeSelectedFile() {
    selectedFile = null;
    clearUploadError();
    document.getElementById("resume-file-input").value = "";
    document.getElementById("file-info").classList.add("hidden");
    document.getElementById("upload-action").classList.add("hidden");
    document.getElementById("upload-progress-wrap").classList.add("hidden");
}

async function uploadAndAnalyzeResume() {
    if (!currentUser) {
        openAuthModal("login");
        showToast("Please log in to upload and analyze your resume.", "warning");
        return;
    }
    if (!selectedFile) return;

    clearUploadError();
    const btn = document.getElementById("analyze-btn");
    const progWrap = document.getElementById("upload-progress-wrap");
    const progBar = document.getElementById("upload-progress-bar");
    const progPct = document.getElementById("upload-progress-pct");
    const progLabel = document.getElementById("upload-progress-label");

    btn.disabled = true;
    btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Analyzing...`;
    progWrap.classList.remove("hidden");
    progBar.style.width = "10%";
    progPct.textContent = "10%";
    progLabel.textContent = "Uploading resume...";

    try {
        const res = await API.uploadResumeWithProgress(selectedFile, (pct) => {
            progBar.style.width = `${pct}%`;
            progPct.textContent = `${pct}%`;
            if (pct >= 100) progLabel.textContent = "Running NLP extraction & scoring...";
        });
        await refreshMyResumes();
        currentResumeId = res.resume_id;
        renderResumeSwitchers();
        removeSelectedFile();
        showToast("Resume analyzed successfully!", "success");
        if (res.warnings && res.warnings.length > 0) {
            showToast(res.warnings[0], "warning");
        }
        showView("analysis");
    } catch (err) {
        showUploadError(err.message);
        progWrap.classList.add("hidden");
    } finally {
        btn.disabled = false;
        btn.innerHTML = `<i class="fa-solid fa-bolt"></i> Analyze Resume`;
    }
}

async function loadSampleResumes() {
    const grid = document.getElementById("sample-resumes-grid");
    const badge = document.getElementById("sample-count-badge");
    if (!grid) return;
    try {
        const items = await API.listSampleResumes();
        badge.textContent = `${items.length} Samples Ready`;
        grid.innerHTML = items
            .map(
                (s) => `
            <button onclick="analyzeSampleResume('${escapeHtml(s.filename)}')" class="p-3 bg-slate-800/80 hover:bg-slate-700/80 rounded-xl border border-slate-700 text-left transition flex items-center justify-between gap-2">
                <div class="min-w-0">
                    <p class="text-xs font-semibold text-white truncate">${escapeHtml(s.label)}</p>
                    <p class="text-[11px] text-slate-400">${escapeHtml(s.format)} • ${s.size_kb} KB</p>
                </div>
                <i class="fa-solid fa-arrow-right text-xs text-indigo-400 shrink-0"></i>
            </button>`
            )
            .join("");
    } catch {
        badge.textContent = "Unavailable";
    }
}

async function analyzeSampleResume(filename) {
    if (!currentUser) {
        openAuthModal("login");
        showToast("Log in (or click Fill Demo Login) to analyze a sample resume.", "warning");
        return;
    }
    try {
        showToast(`Analyzing ${filename}...`, "info");
        const res = await API.analyzeSampleResume(filename);
        await refreshMyResumes();
        currentResumeId = res.resume_id;
        renderResumeSwitchers();
        showToast("Sample resume analyzed!", "success");
        showView("analysis");
    } catch (err) {
        showUploadError(err.message);
    }
}

async function deleteCurrentResume() {
    if (!currentResumeId) return;
    if (!confirm("Delete this resume and its stored analysis from your account?")) return;
    try {
        await API.deleteResume(currentResumeId);
        await refreshMyResumes();
        showToast("Resume deleted.", "success");
        loadResumeAnalysisView();
    } catch (err) {
        showToast(err.message, "error");
    }
}

// ================= ANALYSIS VIEW =================

async function loadResumeAnalysisView() {
    const empty = document.getElementById("analysis-empty");
    const content = document.getElementById("analysis-content");
    if (!currentUser || !currentResumeId) {
        empty.classList.remove("hidden");
        content.classList.add("hidden");
        return;
    }

    try {
        const data = await API.getResumeAnalysis(currentResumeId);
        empty.classList.add("hidden");
        content.classList.remove("hidden");
        renderResumeSwitchers();

        const info = data.candidate_info || {};
        document.getElementById("an-candidate-name").textContent = info.name || "Unnamed Candidate";
        document.getElementById("an-filename").textContent = `Source file: ${data.filename}`;
        document.getElementById("an-score-value").textContent = Math.round(data.resume_score);
        document.getElementById("score-circle-path").setAttribute("stroke-dasharray", `${Math.round(data.resume_score)}, 100`);

        document.getElementById("an-email").textContent = info.email || "Not detected";
        document.getElementById("an-phone").textContent = info.phone || "Not detected";
        document.getElementById("an-location").textContent = info.location || "Not detected";

        const li = document.getElementById("an-linkedin");
        li.textContent = info.linkedin ? info.linkedin.replace(/^https?:\/\//, "") : "Not detected";
        li.href = info.linkedin || "#";
        li.style.pointerEvents = info.linkedin ? "auto" : "none";

        const gh = document.getElementById("an-github");
        gh.textContent = info.github ? info.github.replace(/^https?:\/\//, "") : "Not detected";
        gh.href = info.github || "#";
        gh.style.pointerEvents = info.github ? "auto" : "none";

        // Warnings
        const warnBox = document.getElementById("an-warnings-box");
        if (data.warnings && data.warnings.length > 0) {
            warnBox.innerHTML = data.warnings
                .map((w) => `<p><i class="fa-solid fa-triangle-exclamation mr-2 text-amber-400"></i>${escapeHtml(w)}</p>`)
                .join("");
            warnBox.classList.remove("hidden");
        } else {
            warnBox.classList.add("hidden");
        }

        // Breakdown
        const sb = data.score_breakdown || {};
        document.getElementById("sb-skills").textContent = `${sb.skills?.score ?? 0}%`;
        document.getElementById("sb-edu").textContent = `${sb.education?.score ?? 0}%`;
        document.getElementById("sb-exp").textContent = `${sb.experience?.score ?? 0}%`;
        document.getElementById("sb-projects").textContent = `${sb.projects?.score ?? 0}%`;
        document.getElementById("sb-certs").textContent = `${sb.certifications?.score ?? 0}%`;
        document.getElementById("sb-comp").textContent = `${sb.completeness?.score ?? 0}%`;

        // Improvement tips
        const recList = document.getElementById("an-recommendations-list");
        recList.innerHTML = (data.recommendations && data.recommendations.length > 0)
            ? data.recommendations.map((r) => `<li class="flex items-start gap-2"><i class="fa-solid fa-arrow-trend-up text-indigo-400 mt-1 text-xs"></i><span>${escapeHtml(r)}</span></li>`).join("")
            : `<li class="text-emerald-400"><i class="fa-solid fa-check-circle mr-1.5"></i>Great completeness! Keep tailoring your skills for each target role.</li>`;

        // Skills by category
        document.getElementById("an-skill-count").textContent = data.skill_count;
        const sc = document.getElementById("an-skills-container");
        const cats = Object.entries(data.skills_by_category || {}).filter(([, arr]) => arr.length > 0);
        if (cats.length === 0) {
            sc.innerHTML = `<p class="text-sm text-amber-300 col-span-full">No technical skills detected. Add a clear Skills section to improve matching accuracy.</p>`;
        } else {
            sc.innerHTML = cats
                .map(
                    ([cat, arr]) => `
                <div class="bg-slate-800/60 p-4 rounded-xl border border-slate-700 space-y-2">
                    <h4 class="text-xs font-bold uppercase tracking-wider text-indigo-300">${escapeHtml(cat)} (${arr.length})</h4>
                    <div class="flex flex-wrap gap-1.5">
                        ${arr.map((s) => `<span class="px-2.5 py-1 bg-indigo-500/10 text-indigo-200 border border-indigo-500/20 text-xs rounded-md">${escapeHtml(s)}</span>`).join("")}
                    </div>
                </div>`
                )
                .join("");
        }

        // Education
        const eduEl = document.getElementById("an-education-list");
        eduEl.innerHTML = (data.education && data.education.length > 0)
            ? data.education.map((e) => `
                <div class="p-3 bg-slate-800/50 rounded-xl border border-slate-700/60 space-y-0.5">
                    <p class="font-semibold text-white text-sm">${escapeHtml(e.degree || "Degree")}${e.specialization ? ` — ${escapeHtml(e.specialization)}` : ""}</p>
                    <p class="text-xs text-slate-400">${escapeHtml(e.institution || "Institution not specified")}${e.graduation_year ? ` • ${escapeHtml(e.graduation_year)}` : ""}${e.grade ? ` • Score: ${escapeHtml(e.grade)}` : ""}</p>
                </div>`).join("")
            : `<p class="text-xs text-slate-400">No education entries detected.</p>`;

        // Certifications
        const certEl = document.getElementById("an-certifications-list");
        certEl.innerHTML = (data.certifications && data.certifications.length > 0)
            ? data.certifications.map((c) => `<span class="px-3 py-1.5 bg-violet-500/10 text-violet-200 border border-violet-500/30 text-xs rounded-lg"><i class="fa-solid fa-award mr-1 text-violet-400"></i>${escapeHtml(c)}</span>`).join("")
            : `<p class="text-xs text-slate-400">No certifications detected.</p>`;

        // Projects
        const projEl = document.getElementById("an-projects-list");
        projEl.innerHTML = (data.projects && data.projects.length > 0)
            ? data.projects.map((p) => `
                <div class="p-3 bg-slate-800/50 rounded-xl border border-slate-700/60 space-y-1">
                    <p class="font-semibold text-white text-sm">${escapeHtml(p.name)}</p>
                    ${p.technologies ? `<p class="text-xs text-indigo-300 font-medium">Tech: ${escapeHtml(p.technologies)}</p>` : ""}
                    ${p.description ? `<p class="text-xs text-slate-400">${escapeHtml(p.description)}</p>` : ""}
                </div>`).join("")
            : `<p class="text-xs text-slate-400">No projects detected.</p>`;

        // Experience
        document.getElementById("an-exp-years").textContent = `${data.years_of_experience} yr${data.years_of_experience === 1 ? "" : "s"}`;
        const expEl = document.getElementById("an-experience-list");
        expEl.innerHTML = (data.experience && data.experience.length > 0)
            ? data.experience.map((ex) => `
                <div class="p-3 bg-slate-800/50 rounded-xl border border-slate-700/60 space-y-1">
                    <div class="flex flex-wrap justify-between gap-2">
                        <p class="font-semibold text-white text-sm">${escapeHtml(ex.role || "Role")}</p>
                        ${ex.duration ? `<span class="text-xs text-indigo-300">${escapeHtml(ex.duration)}</span>` : ""}
                    </div>
                    ${ex.company ? `<p class="text-xs text-slate-300">${escapeHtml(ex.company)}</p>` : ""}
                    ${ex.responsibilities ? `<p class="text-xs text-slate-400">${escapeHtml(ex.responsibilities)}</p>` : ""}
                </div>`).join("")
            : `<p class="text-xs text-slate-400">No internship/work experience detected (fresher profile).</p>`;
    } catch (err) {
        showToast(err.message, "error");
        empty.classList.remove("hidden");
        content.classList.add("hidden");
    }
}

// ================= RECOMMENDATIONS & SKILL GAP =================

async function loadRecommendationsView() {
    const empty = document.getElementById("rec-empty");
    const content = document.getElementById("rec-content");
    if (!currentUser || !currentResumeId) {
        empty.classList.remove("hidden");
        content.classList.add("hidden");
        return;
    }

    try {
        const data = await API.getRecommendations(currentResumeId, 10);
        lastRecommendations = data.recommendations || [];
        empty.classList.add("hidden");
        content.classList.remove("hidden");
        renderResumeSwitchers();

        document.getElementById("rec-top-role").textContent = `${data.top_recommended_role} (${data.top_match_percentage}%)`;

        // Skill Gap Overview
        const gap = data.skill_gap_overview || {};
        document.getElementById("gap-you-have").innerHTML = (gap.you_have || []).length > 0
            ? gap.you_have.map((s) => `<span class="px-2.5 py-1 bg-emerald-500/10 text-emerald-300 border border-emerald-500/20 text-xs rounded-md">${escapeHtml(s)}</span>`).join("")
            : `<span class="text-xs text-slate-400">No skills detected yet.</span>`;

        document.getElementById("gap-you-need").innerHTML = (gap.you_need || []).length > 0
            ? gap.you_need.map((s) => `<span class="px-2.5 py-1 bg-amber-500/10 text-amber-300 border border-amber-500/20 text-xs rounded-md">${escapeHtml(s)}</span>`).join("")
            : `<span class="text-xs text-emerald-300">No missing skills across top matches!</span>`;

        document.getElementById("gap-learning").innerHTML = (gap.recommended_learning || []).length > 0
            ? gap.recommended_learning.map((g) => `
                <div class="p-2.5 bg-slate-900 rounded-lg border border-slate-700/60">
                    <p class="font-semibold text-white">${escapeHtml(g.skill)} <span class="text-[10px] font-normal text-slate-400">(${escapeHtml(g.priority)} • ${g.needed_in_top_jobs} top jobs)</span></p>
                    <p class="text-slate-400 mt-0.5">${escapeHtml(g.recommendation)}</p>
                </div>`).join("")
            : `<p class="text-emerald-300">Great coverage! Focus on deep projects and interview practice.</p>`;

        // Top 10 cards
        const container = document.getElementById("recommendations-container");
        container.innerHTML = lastRecommendations
            .map((job, idx) => {
                const badgeColor =
                    job.match_percentage >= 70
                        ? "text-emerald-300 bg-emerald-500/10 border-emerald-500/30"
                        : job.match_percentage >= 50
                        ? "text-indigo-300 bg-indigo-500/10 border-indigo-500/30"
                        : "text-amber-300 bg-amber-500/10 border-amber-500/30";

                return `
                <div class="bg-slate-900 p-5 rounded-2xl border border-slate-800 hover-glow space-y-4">
                    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-3">
                        <div>
                            <div class="flex items-center gap-2.5">
                                <span class="w-7 h-7 rounded-full bg-slate-800 text-xs font-bold text-slate-300 flex items-center justify-center">#${idx + 1}</span>
                                <h3 class="text-lg font-bold text-white">${escapeHtml(job.job_title)}</h3>
                            </div>
                            <p class="text-xs text-slate-400 mt-1">${escapeHtml(job.company)} • ${escapeHtml(job.location)} • ${escapeHtml(job.employment_type)} • Exp: ${job.experience_years} yrs • ${escapeHtml(job.salary)}</p>
                        </div>
                        <div class="flex items-center gap-2 shrink-0">
                            <span class="px-3.5 py-1.5 rounded-xl border font-bold text-sm ${badgeColor}">${job.match_percentage}% Match</span>
                        </div>
                    </div>

                    <div class="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                        <div class="bg-slate-800/40 p-3 rounded-xl border border-slate-800 space-y-1.5">
                            <h4 class="font-bold text-emerald-400">Matching Skills (${job.matching_skills.length})</h4>
                            <div class="flex flex-wrap gap-1">
                                ${job.matching_skills.length ? job.matching_skills.map((s) => `<span class="px-2 py-0.5 bg-emerald-500/10 text-emerald-300 rounded">${escapeHtml(s)}</span>`).join("") : `<span class="text-slate-500">None</span>`}
                            </div>
                        </div>
                        <div class="bg-slate-800/40 p-3 rounded-xl border border-slate-800 space-y-1.5">
                            <h4 class="font-bold text-amber-400">Missing Skills (${job.missing_skills.length})</h4>
                            <div class="flex flex-wrap gap-1">
                                ${job.missing_skills.length ? job.missing_skills.map((s) => `<span class="px-2 py-0.5 bg-amber-500/10 text-amber-300 rounded">${escapeHtml(s)}</span>`).join("") : `<span class="text-emerald-400">All listed skills matched!</span>`}
                            </div>
                        </div>
                    </div>

                    <div class="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
                        <span>Text Sim: <strong class="text-slate-200">${job.score_details.text_similarity}%</strong> • Skill: <strong class="text-slate-200">${job.score_details.skill_match}%</strong> • Exp: <strong class="text-slate-200">${job.score_details.experience_match}%</strong> • Edu: <strong class="text-slate-200">${job.score_details.education_match}%</strong></span>
                        <div class="flex gap-2">
                            <button onclick="openRecommendedJobModal(${idx})" class="px-3.5 py-1.5 bg-slate-800 hover:bg-slate-700 text-white rounded-lg font-medium transition">View Details</button>
                            <a href="${escapeHtml(job.application_url)}" target="_blank" rel="noopener" class="px-3.5 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg font-medium transition">Apply (Demo)</a>
                        </div>
                    </div>
                </div>`;
            })
            .join("");
    } catch (err) {
        showToast(err.message, "error");
        empty.classList.remove("hidden");
        content.classList.add("hidden");
    }
}

function openRecommendedJobModal(index) {
    const job = lastRecommendations[index];
    if (!job) return;
    document.getElementById("jm-title").textContent = `${job.job_title} — ${job.match_percentage}% Match`;
    document.getElementById("jm-meta").textContent = `${job.company} • ${job.location} • ${job.employment_type} • ${job.experience_years} yrs • ${job.salary}`;
    document.getElementById("jm-body").innerHTML = `
        <p>${escapeHtml(job.description)}</p>
        ${job.responsibilities ? `<div><h4 class="font-semibold text-white mb-1">Responsibilities</h4><p class="text-slate-400 text-xs">${escapeHtml(job.responsibilities)}</p></div>` : ""}
        <div><h4 class="font-semibold text-white mb-1">Education Required</h4><p class="text-slate-400 text-xs">${escapeHtml(job.education)}</p></div>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div class="p-3 rounded-xl bg-slate-800/60"><h4 class="font-bold text-emerald-400 mb-1">Matching Skills</h4><p>${job.matching_skills.map(escapeHtml).join(", ") || "None"}</p></div>
            <div class="p-3 rounded-xl bg-slate-800/60"><h4 class="font-bold text-amber-400 mb-1">Missing Skills</h4><p>${job.missing_skills.map(escapeHtml).join(", ") || "None"}</p></div>
        </div>
        ${job.skill_gap_recommendations.length ? `<div><h4 class="font-semibold text-indigo-300 mb-1.5">Recommended Learning</h4><ul class="space-y-1.5 text-xs text-slate-300">${job.skill_gap_recommendations.map((g) => `<li><strong>${escapeHtml(g.skill)}:</strong> ${escapeHtml(g.recommendation)}</li>`).join("")}</ul></div>` : ""}
        <div class="flex justify-end pt-2 border-t border-slate-800">
            <a href="${escapeHtml(job.application_url)}" target="_blank" rel="noopener" class="px-5 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold">Apply (Demo Placeholder Link)</a>
        </div>
    `;
    document.getElementById("job-modal").classList.remove("hidden");
}

async function openJobDetailModal(jobId) {
    try {
        const job = await API.getJobById(jobId);
        document.getElementById("jm-title").textContent = job.title;
        document.getElementById("jm-meta").textContent = `${job.company} • ${job.location} • ${job.employment_type} • ${job.experience_years} yrs • ${job.salary}`;
        document.getElementById("jm-body").innerHTML = `
            <p>${escapeHtml(job.description)}</p>
            ${job.responsibilities ? `<div><h4 class="font-semibold text-white mb-1">Responsibilities</h4><p class="text-slate-400 text-xs">${escapeHtml(job.responsibilities)}</p></div>` : ""}
            <div><h4 class="font-semibold text-white mb-1">Education</h4><p class="text-slate-400 text-xs">${escapeHtml(job.education)}</p></div>
            <div><h4 class="font-semibold text-indigo-300 mb-1">Required Skills</h4><div class="flex flex-wrap gap-1.5">${(job.required_skills || []).map((s) => `<span class="px-2 py-0.5 bg-indigo-500/10 text-indigo-200 text-xs rounded">${escapeHtml(s)}</span>`).join("")}</div></div>
            ${(job.preferred_skills || []).length ? `<div><h4 class="font-semibold text-slate-300 mb-1">Preferred Skills</h4><div class="flex flex-wrap gap-1.5">${job.preferred_skills.map((s) => `<span class="px-2 py-0.5 bg-slate-800 text-slate-300 text-xs rounded">${escapeHtml(s)}</span>`).join("")}</div></div>` : ""}
            <div class="flex justify-end pt-2 border-t border-slate-800">
                <a href="${escapeHtml(job.application_url)}" target="_blank" rel="noopener" class="px-5 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold">Apply (Demo Placeholder Link)</a>
            </div>
        `;
        document.getElementById("job-modal").classList.remove("hidden");
    } catch (err) {
        showToast(err.message, "error");
    }
}

function closeJobModal() {
    document.getElementById("job-modal").classList.add("hidden");
}

// ================= JOB SEARCH =================

function resetJobFilters() {
    document.getElementById("filter-q").value = "";
    document.getElementById("filter-location").value = "All";
    document.getElementById("filter-skill").value = "";
    document.getElementById("filter-type").value = "All";
    document.getElementById("filter-exp").value = "";
    executeJobSearch();
}

async function executeJobSearch() {
    const grid = document.getElementById("jobs-grid-container");
    const countBadge = document.getElementById("jobs-result-count");
    if (!grid) return;

    try {
        const res = await API.searchJobs({
            q: document.getElementById("filter-q")?.value.trim(),
            location: document.getElementById("filter-location")?.value,
            skill: document.getElementById("filter-skill")?.value.trim(),
            employment_type: document.getElementById("filter-type")?.value,
            max_experience: document.getElementById("filter-exp")?.value,
        });
        countBadge.textContent = `${res.count} job${res.count === 1 ? "" : "s"}`;

        if (!res.jobs || res.jobs.length === 0) {
            grid.innerHTML = `<div class="col-span-full bg-slate-900 p-10 rounded-2xl border border-slate-800 text-center text-slate-400 text-sm">No sample jobs matched your filters. Try clearing one or more filters.</div>`;
            return;
        }

        grid.innerHTML = res.jobs
            .map(
                (job) => `
            <div class="bg-slate-900 p-5 rounded-2xl border border-slate-800 hover-glow space-y-3 flex flex-col">
                <div class="flex justify-between items-start gap-2">
                    <div>
                        <h3 class="text-base font-bold text-white">${escapeHtml(job.title)}</h3>
                        <p class="text-xs text-slate-400">${escapeHtml(job.company)} • ${escapeHtml(job.location)} • ${job.experience_years} yrs</p>
                    </div>
                    <span class="px-2.5 py-1 bg-slate-800 text-slate-300 rounded-lg text-[11px] font-medium border border-slate-700 shrink-0">${escapeHtml(job.employment_type)}</span>
                </div>
                <p class="text-xs text-slate-300 line-clamp-2 flex-grow">${escapeHtml(job.description)}</p>
                <div class="flex flex-wrap gap-1.5">
                    ${(job.required_skills || []).slice(0, 6).map((s) => `<span class="px-2 py-0.5 bg-indigo-500/10 text-indigo-300 text-[11px] rounded border border-indigo-500/20">${escapeHtml(s)}</span>`).join("")}
                </div>
                <div class="flex justify-between items-center pt-2 border-t border-slate-800 text-xs">
                    <span class="font-semibold text-slate-200">${escapeHtml(job.salary)}</span>
                    <button onclick="openJobDetailModal(${job.id})" class="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg font-medium transition">Details</button>
                </div>
            </div>`
            )
            .join("");
    } catch (err) {
        showToast(err.message, "error");
    }
}

// ================= DASHBOARD =================

async function loadDashboardView() {
    const empty = document.getElementById("dash-empty");
    const content = document.getElementById("dash-content");
    if (!currentUser || !currentResumeId) {
        empty.classList.remove("hidden");
        content.classList.add("hidden");
        return;
    }

    try {
        const stats = await API.getDashboardStats(currentResumeId);
        empty.classList.add("hidden");
        content.classList.remove("hidden");
        renderResumeSwitchers();

        document.getElementById("dash-score").textContent = Math.round(stats.resume_score);
        document.getElementById("dash-skills").textContent = stats.skills_count;
        document.getElementById("dash-projects").textContent = stats.projects_count;
        document.getElementById("dash-certs").textContent = stats.certifications_count;
        document.getElementById("dash-exp").textContent = `${stats.years_of_experience} yrs`;
        document.getElementById("dash-top-match").textContent = `${stats.top_match_percentage}%`;
        document.getElementById("dash-top-role").textContent = `${stats.top_recommended_role} (${stats.top_match_percentage}%)`;

        // Chart 1: Skills Distribution
        if (skillsChartInstance) skillsChartInstance.destroy();
        const skillLabels = Object.keys(stats.skills_distribution || {});
        const skillValues = Object.values(stats.skills_distribution || {});
        skillsChartInstance = new Chart(document.getElementById("chart-skills-dist").getContext("2d"), {
            type: "doughnut",
            data: {
                labels: skillLabels.length ? skillLabels : ["No skills detected"],
                datasets: [{
                    data: skillValues.length ? skillValues : [1],
                    backgroundColor: skillValues.length
                        ? ["#6366f1", "#8b5cf6", "#ec4899", "#10b981", "#f59e0b", "#06b6d4", "#3b82f6", "#f43f5e", "#14b8a6", "#a855f7", "#eab308"]
                        : ["#334155"],
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: "right", labels: { color: "#94a3b8", font: { size: 11 } } } },
            },
        });

        // Chart 2: Top 5 Job Matches
        if (jobMatchesChartInstance) jobMatchesChartInstance.destroy();
        jobMatchesChartInstance = new Chart(document.getElementById("chart-job-matches").getContext("2d"), {
            type: "bar",
            data: {
                labels: (stats.top_matching_jobs || []).map((j) => j.job_title),
                datasets: [{
                    label: "Match %",
                    data: (stats.top_matching_jobs || []).map((j) => j.match_percentage),
                    backgroundColor: "#6366f1",
                    borderRadius: 6,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    x: { ticks: { color: "#94a3b8", font: { size: 10 } }, grid: { display: false } },
                    y: { min: 0, max: 100, ticks: { color: "#94a3b8" }, grid: { color: "#1e293b" } },
                },
                plugins: { legend: { display: false } },
            },
        });

        // Chart 3: Skill Gap Frequency Chart
        if (skillGapChartInstance) skillGapChartInstance.destroy();
        const missingMap = stats.skill_gap_summary?.top_missing_skills || {};
        const gapLabels = Object.keys(missingMap);
        const gapValues = Object.values(missingMap);
        skillGapChartInstance = new Chart(document.getElementById("chart-skill-gap").getContext("2d"), {
            type: "bar",
            data: {
                labels: gapLabels.length ? gapLabels : ["No skill gaps"],
                datasets: [{
                    label: "Missing in # of Top 5 Jobs",
                    data: gapValues.length ? gapValues : [0],
                    backgroundColor: "#f59e0b",
                    borderRadius: 6,
                }],
            },
            options: {
                indexAxis: "y",
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    x: { beginAtZero: true, max: 5, ticks: { stepSize: 1, color: "#94a3b8" }, grid: { color: "#1e293b" } },
                    y: { ticks: { color: "#e2e8f0", font: { size: 11 } }, grid: { display: false } },
                },
                plugins: { legend: { display: false } },
            },
        });
    } catch (err) {
        showToast(err.message, "error");
        empty.classList.remove("hidden");
        content.classList.add("hidden");
    }
}
