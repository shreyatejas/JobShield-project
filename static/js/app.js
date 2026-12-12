    // Configure PDF.js worker
    if (window.pdfjsLib) {
      pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
    }

    // =========================================================================
    // 1. CENTRALIZED DASHBOARD STATE  (numbers now come from the Flask API / database)
    // =========================================================================
    const dashboardState = {
      selectedCity: null,
      globalTotal: null,
      totalCases: 0,
      citiesCovered: 0,
      amountLost: 0,
      paymentRequestedCases: 0,
      scamTypes: [],
      platforms: [],
      victims: [],
      monthlyTrend: [],
      cityHotspots: [],
      recentCases: []
    };

    // Map geometry only (pin position on the Earth photo, 674x677 px, + pin colour).
    // Case counts / top scam per city are loaded from the database.
    const CITY_GEO = {
      'Delhi':     { x: 311.6, y: 257.9, color: '#E11D48' },
      'Jaipur':    { x: 302.2, y: 269.2, color: '#D97706' },
      'Kolkata':   { x: 386.1, y: 296.4, color: '#DB2777' },
      'Mumbai':    { x: 283.3,  y: 320.7, color: '#1D4ED8' },
      'Pune':      { x: 289.9,  y: 324.3, color: '#059669' },
      'Hyderabad': { x: 320.7, y: 331.3, color: '#4F46E5' },
      'Bangalore': { x: 315.0, y: 360.3, color: '#0284C7' },
      'Chennai':   { x: 332.8, y: 359.4, color: '#7C3AED' }
    };

    function esc(value) {
      return String(value ?? '').replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
    }

    function applyDashboardData(d) {
      const k = d.kpis;
      dashboardState.totalCases = k.totalCases;
      dashboardState.citiesCovered = k.citiesCovered;
      dashboardState.amountLost = k.amountLost;
      dashboardState.paymentRequestedCases = k.paymentRequestedCases;
      if (!d.selectedCity) dashboardState.globalTotal = k.totalCases;
      dashboardState.scamTypes = d.scamTypes;
      dashboardState.platforms = d.platforms;
      dashboardState.victims = d.victims;
      dashboardState.monthlyTrend = d.monthlyTrend;
      dashboardState.recentCases = d.recentCases;
      dashboardState.allCities = d.cityHotspots;
      dashboardState.cityHotspots = d.cityHotspots
        .filter(h => CITY_GEO[h.city])
        .map(h => ({ ...h, ...CITY_GEO[h.city] }));
    }

    async function loadDashboard(city = dashboardState.selectedCity) {
      try {
        const res = await fetch('/api/dashboard' + (city ? '?city=' + encodeURIComponent(city) : ''));
        if (!res.ok) throw new Error('HTTP ' + res.status);
        applyDashboardData(await res.json());
        renderDashboard();
      } catch (err) {
        showToast('Backend not reachable', 'Start the Flask server with:  python app.py  then open http://127.0.0.1:5000');
      }
    }

    // Sample presets for 1-click testing in Detector tab
    const sampleOffers = {
      whatsapp: `URGENT HIRING!! Work From Home Part-Time Data Entry Job at Global Data Entry Hub (Delhi / Remote).
Earn ₹35,000 to ₹55,000 per month simply typing pages on your mobile!
No interview required. Immediate joining today!
Contact HR Priya on WhatsApp +91-9876543210 and pay ₹2,999 refundable registration & software fee via UPI to get your ID.`,
      email: `Dear Candidate,
Congratulations! Your resume has been shortlisted by TechSolve Pvt Ltd (Pune / Bangalore) for the position of Senior Operations Executive with CTC ₹9.5 LPA.
To release your official Offer Letter, please deposit ₹14,500 as refundable laptop insurance & background verification fee within 24 hours.
Reply to hr.techsolve.careers@gmail.com with payment screenshot.`,
      legit: `Hello,
Thank you for applying to the Software Engineer (Frontend) role at Infosys Limited, Bangalore.
We would like to invite you for a 45-minute technical interview with our engineering panel on Thursday at 11:00 AM via Microsoft Teams.
Please note: We never charge any fee at any stage of recruitment. Reach out to talent.acquisition@infosys.com for queries.`
    };

    let lastAnalysisResult = null;
    let currentInputMode = 'text';
    let extractedOcrText = '';
    let extractedPdfText = '';

    // =========================================================================
    // 2. NAVIGATION & UI SWITCHING
    // =========================================================================
    function switchTab(tabName) {
      const views = {
        dashboard: document.getElementById('viewDashboard'),
        detector: document.getElementById('viewDetector'),
        stack: document.getElementById('viewStack')
      };
      const buttons = {
        dashboard: document.getElementById('tabBtnDashboard'),
        detector: document.getElementById('tabBtnDetector'),
        stack: document.getElementById('tabBtnStack')
      };

      const activeClass = 'px-3.5 py-2 rounded-xl text-xs sm:text-sm font-bold transition-all flex items-center gap-2 bg-white text-navy-950 shadow-sm cursor-pointer';
      const inactiveClass = 'px-3.5 py-2 rounded-xl text-xs sm:text-sm font-bold transition-all flex items-center gap-2 text-blue-100 hover:bg-white/10 hover:text-white cursor-pointer';

      Object.keys(views).forEach(key => {
        if (key === tabName) {
          views[key].classList.remove('hidden');
          buttons[key].className = activeClass;
        } else {
          views[key].classList.add('hidden');
          buttons[key].className = inactiveClass;
        }
      });

      if (tabName === 'dashboard') {
        renderDashboard();
      }
    }

    function toggleRightCardMode(mode) {
      const trendPanel = document.getElementById('monthlyTrendPanel');
      const patternPanel = document.getElementById('fraudPatternsPanel');
      const btnTrend = document.getElementById('btnViewTrend');
      const btnPatterns = document.getElementById('btnViewPatterns');
      const title = document.getElementById('trendCardTitle');
      const subtitle = document.getElementById('trendCardSubtitle');

      if (mode === 'trend') {
        trendPanel.classList.remove('hidden');
        patternPanel.classList.add('hidden');
        title.textContent = 'Monthly Trend of Cases';
        subtitle.textContent = 'Fraud reports received per month';
        btnTrend.className = 'px-2.5 py-1 rounded-lg bg-navy-950 text-white shadow-2xs cursor-pointer';
        btnPatterns.className = 'px-2.5 py-1 rounded-lg text-slate-700 hover:text-navy-950 cursor-pointer';
      } else {
        trendPanel.classList.add('hidden');
        patternPanel.classList.remove('hidden');
        title.textContent = 'Common Fraud Indicators';
        subtitle.textContent = 'Top 3 scammer tactics to watch out for';
        btnPatterns.className = 'px-2.5 py-1 rounded-lg bg-navy-950 text-white shadow-2xs cursor-pointer';
        btnTrend.className = 'px-2.5 py-1 rounded-lg text-slate-700 hover:text-navy-950 cursor-pointer';
      }
    }

    function switchInputMode(mode) {
      currentInputMode = mode;
      const panels = {
        text: document.getElementById('inputPanelText'),
        image: document.getElementById('inputPanelImage'),
        pdf: document.getElementById('inputPanelPdf')
      };
      const btns = {
        text: document.getElementById('modeBtnText'),
        image: document.getElementById('modeBtnImage'),
        pdf: document.getElementById('modeBtnPdf')
      };

      const activeBtn = 'py-2.5 px-2 rounded-xl text-xs font-bold bg-navy-950 text-white shadow-sm flex items-center justify-center gap-1.5 transition cursor-pointer';
      const inactiveBtn = 'py-2.5 px-2 rounded-xl text-xs font-bold text-slate-700 hover:text-navy-950 flex items-center justify-center gap-1.5 transition cursor-pointer';

      Object.keys(panels).forEach(k => {
        if (k === mode) {
          panels[k].classList.remove('hidden');
          btns[k].className = activeBtn;
        } else {
          panels[k].classList.add('hidden');
          btns[k].className = inactiveBtn;
        }
      });
    }

    function loadSample(type) {
      switchInputMode('text');
      document.getElementById('jobTextInput').value = sampleOffers[type];
      runFraudAnalysis();
    }

    function clearDetectorInput() {
      document.getElementById('jobTextInput').value = '';
      extractedOcrText = '';
      extractedPdfText = '';
      document.getElementById('imagePreviewContainer').classList.add('hidden');
      document.getElementById('pdfStatusBanner').classList.add('hidden');
      document.getElementById('resultEmptyState').classList.remove('hidden');
      document.getElementById('resultActiveState').classList.add('hidden');
    }

    // =========================================================================
    // 3. REAL CLIENT-SIDE OCR (TESSERACT.JS) & PDF EXTRACTION (PDF.JS)
    // =========================================================================
    async function handleImageUpload(event) {
      const file = event.target.files?.[0];
      if (!file) return;

      const previewContainer = document.getElementById('imagePreviewContainer');
      const previewImg = document.getElementById('uploadedImagePreview');
      const statusBanner = document.getElementById('ocrStatusBanner');
      const statusText = document.getElementById('ocrStatusText');

      previewImg.src = URL.createObjectURL(file);
      previewContainer.classList.remove('hidden');
      statusBanner.className = 'flex items-center gap-2 text-xs font-semibold text-royal-800 bg-royal-50 px-3 py-2 rounded-xl border border-royal-200';
      statusText.innerHTML = 'Running Tesseract OCR on screenshot... please wait';

      try {
        const result = await Tesseract.recognize(file, 'eng');
        extractedOcrText = (result.data.text || '').trim();
        if (extractedOcrText.length > 10) {
          statusBanner.className = 'flex items-center gap-2 text-xs font-semibold text-emerald-800 bg-emerald-50 px-3 py-2 rounded-xl border border-emerald-200';
          statusText.innerHTML = `<i class="fa-solid fa-circle-check text-emerald-600"></i> Extracted ${extractedOcrText.length} characters from image!`;
          runFraudAnalysis();
        } else {
          statusBanner.className = 'flex items-center gap-2 text-xs font-semibold text-amber-800 bg-amber-50 px-3 py-2 rounded-xl border border-amber-200';
          statusText.innerHTML = 'Low text detected in screenshot. Try a clearer image or paste text.';
        }
      } catch (err) {
        statusBanner.className = 'flex items-center gap-2 text-xs font-semibold text-rose-800 bg-rose-50 px-3 py-2 rounded-xl border border-rose-200';
        statusText.innerHTML = 'Could not read image text. Please try another screenshot.';
      }
    }

    async function handlePdfUpload(event) {
      const file = event.target.files?.[0];
      if (!file) return;

      const statusBanner = document.getElementById('pdfStatusBanner');
      const statusText = document.getElementById('pdfStatusText');
      statusBanner.classList.remove('hidden');
      statusText.textContent = `Reading "${file.name}"...`;

      try {
        const arrayBuffer = await file.arrayBuffer();
        const pdf = await pdfjsLib.getDocument({ data: arrayBuffer }).promise;
        let fullText = '';
        for (let i = 1; i <= Math.min(pdf.numPages, 5); i++) {
          const page = await pdf.getPage(i);
          const content = await page.getTextContent();
          fullText += content.items.map(item => item.str).join(' ') + '\n';
        }
        extractedPdfText = fullText.trim();
        statusText.textContent = `Extracted ${pdf.numPages} page(s) from "${file.name}"`;
        if (extractedPdfText.length > 10) {
          runFraudAnalysis();
        }
      } catch (err) {
        statusText.textContent = 'Error reading PDF file. Please ensure it is a valid text PDF.';
      }
    }

    // =========================================================================
    // 4. AI FRAUD ANALYSIS  (text -> Flask /api/analyze -> ML model + rule engine)
    // =========================================================================
    let analysisBusy = false;

    async function runFraudAnalysis() {
      let rawText = '';
      if (currentInputMode === 'text') rawText = document.getElementById('jobTextInput').value.trim();
      else if (currentInputMode === 'image') rawText = extractedOcrText;
      else if (currentInputMode === 'pdf') rawText = extractedPdfText;

      if (!rawText || rawText.length < 10) {
        showToast('Input Required', 'Please paste a job message, upload a screenshot, or attach a PDF first.');
        return;
      }
      if (analysisBusy) return;
      analysisBusy = true;

      const btn = document.getElementById('analyzeJobBtn');
      const originalBtn = btn.innerHTML;
      btn.disabled = true;
      btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i><span>Analyzing...</span>';

      try {
        const fd = new FormData();
        fd.append('text', rawText);
        const res = await fetch('/api/analyze', { method: 'POST', body: fd });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'Analysis failed');
        renderAnalysisResult(data, rawText);
      } catch (err) {
        const offline = err instanceof TypeError;
        showToast('Analysis failed', offline ? 'Cannot reach the Flask backend. Start it with:  python app.py' : err.message);
      } finally {
        analysisBusy = false;
        btn.disabled = false;
        btn.innerHTML = originalBtn;
      }
    }

    function renderAnalysisResult(data, rawText) {
      const riskScore = data.risk_score;
      const ent = data.entities;
      lastAnalysisResult = {
        riskScore,
        city: ent.city,
        company: ent.company,
        type: ent.scam_type,
        platform: ent.platform,
        amount: data.amount,
        reasonSummary: data.reasons.map(r => r.desc).join(' ')
      };

      document.getElementById('resultEmptyState').classList.add('hidden');
      document.getElementById('resultActiveState').classList.remove('hidden');

      const circle = document.getElementById('gaugeProgressCircle');
      const circumference = 263.89;
      circle.style.strokeDashoffset = circumference - (riskScore / 100) * circumference;

      const badge = document.getElementById('verdictBadge');
      const badgeText = document.getElementById('verdictBadgeText');
      const headline = document.getElementById('verdictHeadline');
      const summary = document.getElementById('verdictSummaryText');

      if (riskScore >= 65) {
        circle.style.stroke = '#E11D48';
        badge.className = 'inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-extrabold bg-rose-100 text-rose-800 border border-rose-200';
        badgeText.textContent = 'HIGH FRAUD RISK';
        headline.textContent = 'Warning: Very likely a job scam';
        summary.textContent = 'Do NOT pay any registration fee or share Aadhaar/PAN copies. Report and block the sender.';
      } else if (riskScore >= 40) {
        circle.style.stroke = '#D97706';
        badge.className = 'inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-extrabold bg-amber-100 text-amber-800 border border-amber-200';
        badgeText.textContent = 'SUSPICIOUS';
        headline.textContent = 'Proceed with caution — verify recruiter';
        summary.textContent = 'Some details look unverified. Confirm this role directly on the company’s official website.';
      } else {
        circle.style.stroke = '#059669';
        badge.className = 'inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-extrabold bg-emerald-100 text-emerald-800 border border-emerald-200';
        badgeText.textContent = 'LIKELY AUTHENTIC';
        headline.textContent = 'Looks like a standard recruitment message';
        summary.textContent = 'No upfront payment demands or common scam bait detected. Still stay alert during interviews.';
      }

      document.getElementById('riskScoreValue').textContent = `${riskScore}%`;
      document.getElementById('autoCompanyTag').textContent = ent.company;
      document.getElementById('autoCityTag').textContent = ent.city;
      document.getElementById('autoTypeTag').textContent = ent.scam_type;

      document.getElementById('explanationReasonsList').innerHTML = data.reasons.map(r => {
        const cfg = r.type === 'danger'
          ? { box: 'bg-rose-50 border-rose-200 text-rose-900', icon: 'fa-circle-xmark text-rose-600' }
          : r.type === 'warning'
            ? { box: 'bg-amber-50 border-amber-200 text-amber-900', icon: 'fa-triangle-exclamation text-amber-600' }
            : { box: 'bg-emerald-50 border-emerald-200 text-emerald-900', icon: 'fa-circle-check text-emerald-600' };
        return `
          <li class="p-2.5 rounded-xl border ${cfg.box} flex items-start gap-2.5">
            <i class="fa-solid ${cfg.icon} mt-0.5"></i>
            <div>
              <span class="font-extrabold block">${esc(r.title)}</span>
              <span class="text-[11px] opacity-90">${esc(r.desc)}</span>
            </div>
          </li>`;
      }).join('');

      let escapedText = esc(rawText);
      const highlight = (list, cls) => list.forEach(kw => {
        const regex = new RegExp(`(${esc(kw).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi');
        escapedText = escapedText.replace(regex, `<mark class="${cls} font-bold px-1 rounded">$1</mark>`);
      });
      highlight(data.red_keywords, 'bg-rose-200/80 text-rose-950');
      highlight(data.green_keywords, 'bg-emerald-200/80 text-emerald-950');
      document.getElementById('highlightedTextPreview').innerHTML = escapedText;

      const logBtn = document.getElementById('logToDashboardBtn');
      logBtn.disabled = false;
      logBtn.className = 'w-full sm:w-auto px-4 py-2.5 rounded-xl bg-navy-950 hover:bg-royal-700 text-white text-xs font-bold shadow-xs transition flex items-center justify-center gap-2 cursor-pointer';
      logBtn.innerHTML = '<i class="fa-solid fa-plus-circle text-sky-300"></i><span>Add Report to Dashboard</span>';
    }

    async function logCurrentCaseToDashboard() {
      if (!lastAnalysisResult) return;
      const r = lastAnalysisResult;
      const logBtn = document.getElementById('logToDashboardBtn');
      logBtn.disabled = true;

      try {
        const res = await fetch('/api/cases', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            city: r.city, company: r.company, type: r.type, platform: r.platform,
            amount: r.amount, risk: r.riskScore, reason: r.reasonSummary
          })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'Could not save report');

        await loadDashboard();   // refresh KPIs, charts, map and table from the database

        logBtn.className = 'w-full sm:w-auto px-4 py-2.5 rounded-xl bg-emerald-600 text-white text-xs font-bold shadow-xs flex items-center justify-center gap-2';
        logBtn.innerHTML = '<i class="fa-solid fa-check"></i><span>Added to Dashboard</span>';
        showToast('Report Added!', `${r.company} (${r.city}) is now saved and live on the Fraud Dashboard.`);
      } catch (err) {
        logBtn.disabled = false;
        showToast('Could not save report', err.message);
      }
    }

    // =========================================================================
    // 5. EARTH GLOBE WITH INDIA HIGHLIGHTED + CITY HOTSPOTS
    // =========================================================================
    function renderIndiaMap() {
      const container = document.getElementById('indiaMapCanvas');
      if (!container) return;

      // India outline (stylised vector). It is placed on the satellite photo of the Earth with GLOBE.* below.
      const exactIndiaOutlinePath = `M294.8,201.6 L294.3,203.2 L293.3,204.2 L290.3,204.9 L286.6,207.1 L285.0,208.5 L284.7,209.9 L285.8,212.1 L289.5,212.8 L291.9,214.9 L292.5,215.9 L292.5,217.6 L290.3,220.0 L289.8,221.1 L289.5,228.5 L290.1,230.0 L291.4,231.2 L295.9,233.1 L297.8,235.2 L297.8,236.7 L295.9,239.1 L295.9,243.1 L293.8,246.0 L292.5,248.6 L291.1,249.8 L289.0,250.5 L288.2,251.2 L286.3,255.5 L284.2,257.4 L281.8,258.6 L279.7,261.7 L277.3,263.9 L274.4,264.6 L272.8,264.4 L271.2,263.2 L270.9,262.4 L269.6,262.2 L266.7,263.4 L264.8,265.6 L261.6,268.2 L261.1,270.3 L261.6,271.5 L264.3,273.7 L264.8,274.6 L264.8,277.5 L266.4,279.2 L268.3,280.4 L268.8,281.3 L268.8,282.0 L269.6,283.2 L269.6,284.9 L269.1,285.8 L267.5,287.0 L263.5,288.0 L261.6,287.5 L258.4,287.8 L255.5,287.0 L253.9,288.5 L250.2,289.4 L250.2,293.0 L252.1,293.5 L255.8,296.6 L256.3,297.5 L256.3,299.2 L255.0,301.4 L255.5,302.8 L259.0,305.7 L261.6,309.0 L265.1,311.9 L266.9,312.8 L269.9,312.8 L272.3,311.9 L277.8,310.7 L279.7,311.2 L280.8,312.1 L281.3,313.1 L281.3,314.5 L280.0,316.6 L279.7,320.0 L281.3,327.6 L283.7,335.7 L284.0,340.5 L286.1,345.5 L291.1,352.7 L291.7,356.3 L294.0,364.6 L295.4,367.0 L298.8,370.1 L299.9,372.0 L301.0,375.4 L302.8,378.5 L303.6,383.0 L306.5,389.7 L309.7,392.3 L310.3,394.0 L317.7,394.0 L318.2,392.3 L319.8,390.4 L319.8,389.2 L320.4,388.3 L322.0,387.1 L326.7,386.4 L326.7,383.0 L327.5,381.6 L329.4,380.2 L331.5,379.9 L333.4,379.2 L332.6,376.8 L332.3,368.9 L336.8,361.1 L335.5,356.3 L334.7,354.8 L334.7,347.9 L335.5,346.5 L337.1,345.3 L340.3,344.8 L342.9,341.7 L344.8,341.2 L346.9,341.2 L348.8,340.5 L350.4,338.6 L350.4,337.4 L350.9,336.5 L352.2,335.3 L355.2,334.1 L356.0,333.4 L357.6,330.3 L362.9,326.9 L367.1,321.4 L369.5,319.3 L374.6,317.8 L378.0,315.2 L379.9,311.9 L379.9,309.2 L381.5,307.3 L385.2,305.9 L387.6,304.5 L391.3,304.5 L392.1,304.0 L392.6,302.6 L391.6,298.7 L391.6,296.1 L389.7,292.3 L390.0,288.9 L387.9,285.8 L387.9,284.4 L388.4,283.5 L391.3,281.1 L393.2,280.6 L396.9,281.8 L400.9,281.8 L403.8,281.3 L406.5,281.8 L408.0,283.7 L408.0,285.1 L406.5,287.0 L404.3,288.0 L403.5,289.9 L403.8,291.3 L405.1,293.7 L407.3,295.6 L410.2,295.6 L412.0,296.1 L413.6,298.0 L413.9,300.9 L414.7,302.3 L415.8,303.0 L417.3,303.0 L418.7,300.6 L418.4,295.4 L420.0,293.0 L420.0,290.6 L421.6,288.7 L424.3,287.5 L426.1,283.0 L426.7,277.7 L428.5,274.4 L428.5,270.8 L433.6,265.1 L435.4,264.6 L437.3,265.1 L439.4,265.1 L441.3,264.6 L441.3,256.5 L437.8,255.5 L436.5,254.3 L435.4,251.9 L433.0,249.3 L430.6,249.3 L428.2,251.2 L426.4,251.7 L423.2,250.5 L422.1,250.5 L420.5,251.7 L419.5,253.6 L418.4,254.6 L415.0,255.3 L413.9,257.4 L411.8,258.9 L409.4,261.3 L407.3,261.7 L404.6,260.8 L404.1,261.0 L404.1,263.9 L405.1,265.3 L405.1,266.7 L404.6,267.7 L403.0,268.9 L398.7,268.9 L394.5,270.1 L391.3,269.6 L389.7,268.4 L389.2,267.5 L388.7,263.6 L387.9,262.2 L386.8,261.7 L384.4,261.7 L382.5,262.4 L382.0,262.9 L382.5,263.9 L382.5,266.0 L382.0,267.0 L382.5,270.8 L380.9,272.7 L379.1,273.2 L377.2,272.7 L374.0,273.0 L369.5,271.5 L366.1,271.3 L364.5,270.6 L362.1,267.9 L360.2,267.2 L356.5,267.0 L353.6,267.9 L351.7,267.5 L348.8,265.6 L344.8,265.1 L343.7,264.6 L340.6,261.7 L336.0,259.8 L334.4,257.9 L334.7,254.6 L335.2,253.6 L338.7,251.0 L338.7,249.1 L335.8,247.6 L332.8,245.5 L329.9,244.3 L327.8,242.2 L325.7,240.7 L324.9,239.3 L324.9,237.9 L325.4,236.9 L328.6,234.8 L329.7,233.6 L329.7,232.4 L328.9,231.2 L328.9,229.5 L327.5,227.6 L327.5,226.2 L330.2,222.1 L333.4,219.2 L333.4,218.0 L334.7,215.9 L334.7,214.5 L334.2,213.5 L331.8,211.6 L328.3,210.4 L326.7,211.1 L323.3,211.4 L320.1,212.8 L317.2,212.8 L315.8,211.8 L313.7,211.4 L311.6,209.0 L308.7,207.8 L304.1,203.2 L303.6,201.6 Z`;

      const G = GLOBE;
      const vb = currentGlobeViewBox();
      const stars = GLOBE_STARS.map(s => `<circle cx="${s[0]}" cy="${s[1]}" r="${s[2]}" fill="#FFFFFF" opacity="${s[3]}"/>`).join('');

      let hotspotsSvg = '';
      dashboardState.cityHotspots.forEach(spot => {
        const px = G.ox + G.sx * spot.x;
        const py = G.oy + G.sy * spot.y;
        const radius = Math.max(7.5, Math.min(14.5, spot.count * 0.78));
        const isSelected = dashboardState.selectedCity === spot.city;
        const activeFill = isSelected ? '#E11D48' : spot.color;
        // labels go left / right of the pin so neighbouring cities do not collide
        const side = GLOBE_LABEL_SIDE[spot.city] || 'below';
        const lab = side === 'left' ? { x: -(radius + 6), y: 4, anchor: 'end' }
                  : side === 'right' ? { x: radius + 6, y: 4, anchor: 'start' }
                  : { x: 0, y: radius + 13, anchor: 'middle' };

        hotspotsSvg += `
          <g data-pin data-radius="${radius}" transform="translate(${px} ${py})" class="cursor-pointer"
             onmouseenter="showMapTooltip(event, '${spot.city}', ${spot.count}, '${spot.topScam}')"
             onmouseleave="hideMapTooltip()"
             onclick="filterByCity('${spot.city}')">
            <circle r="${radius + 7}" fill="transparent"></circle>
            <circle r="${radius + 3.5}" fill="${activeFill}" class="pulse-ring"></circle>
            <circle r="${radius}" fill="${activeFill}" stroke="#FFFFFF" stroke-width="2.2"></circle>
            <text data-pin-detail y="3.4" text-anchor="middle" fill="#FFFFFF" font-size="9.5" font-weight="800" font-family="Inter, sans-serif">${spot.count}</text>
            <text data-pin-detail x="${lab.x}" y="${lab.y}" text-anchor="${lab.anchor}" fill="#FFFFFF" font-size="10.5" font-weight="800" font-family="Inter, sans-serif" style="paint-order: stroke; stroke: #020617; stroke-width: 3px; stroke-linejoin: round;">${spot.city}</text>
          </g>
        `;
      });

      container.innerHTML = `
        <svg id="globeSvg" viewBox="${vb}" preserveAspectRatio="xMidYMid meet" class="w-full h-full select-none" role="img" aria-label="Globe of the Earth with India highlighted and scam hotspots marked">
          <defs>
            <clipPath id="globeClip"><circle cx="${G.cx}" cy="${G.cy}" r="${G.r}" /></clipPath>
            <filter id="indiaGlow" x="-20%" y="-20%" width="140%" height="140%">
              <feDropShadow dx="0" dy="0" stdDeviation="4" flood-color="#FBBF24" flood-opacity="0.9" />
            </filter>
          </defs>
          ${stars}
          <circle cx="${G.cx}" cy="${G.cy}" r="${G.r + 14}" fill="#2563EB" opacity="0.16" />
          <circle cx="${G.cx}" cy="${G.cy}" r="${G.r + 6}" fill="#38BDF8" opacity="0.18" />
          <g clip-path="url(#globeClip)">
            <image href="/static/img/earth.jpg" x="0" y="0" width="${G.w}" height="${G.h}" />
          </g>
          <g transform="matrix(${G.sx} 0 0 ${G.sy} ${G.ox} ${G.oy})">
            <path d="${exactIndiaOutlinePath}" fill="none" stroke="#FFFFFF" stroke-width="2.2" vector-effect="non-scaling-stroke" stroke-linejoin="round" filter="url(#indiaGlow)" />
          </g>
          <text data-globe-label x="352" y="438" text-anchor="middle" fill="#FFFFFF" font-size="19" font-weight="800" letter-spacing="5" font-family="Inter, sans-serif" style="paint-order: stroke; stroke: #020617; stroke-width: 4px; stroke-linejoin: round;">INDIA</text>
          ${hotspotsSvg}
        </svg>
      `;

      applyGlobeView(globeT);
      updateGlobeButton();

      // first load: start as the whole Earth, then glide into India
      if (!globeAutoZoomDone && dashboardState.cityHotspots.length) {
        globeAutoZoomDone = true;
        setTimeout(() => animateGlobeTo(1), 1300);
      }
    }

    // ---- globe geometry & zoom ------------------------------------------------------------------
    // Earth photo size (674x677 px) and the visible globe circle. The India outline and the pins are already in photo coordinates.
    const GLOBE = { w: 674, h: 677, cx: 330, cy: 334, r: 328, sx: 1, sy: 1, ox: 0, oy: 0 };
    const GLOBE_VIEWS = { globe: { x: 0, y: 0, w: 674, h: 677 }, india: { x: 205, y: 178, w: 272, h: 272 } };
    const GLOBE_STARS = (() => {
      let seed = 7; const out = [];
      const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
      for (let i = 0; i < 90; i++) out.push([Math.round(rnd() * 800 - 60), Math.round(rnd() * 800 - 60), +(0.6 + rnd() * 1.3).toFixed(1), +(0.35 + rnd() * 0.6).toFixed(2)]);
      return out;
    })();
    const GLOBE_LABEL_SIDE = { Delhi: 'right', Jaipur: 'left', Mumbai: 'left', Pune: 'below', Hyderabad: 'right', Chennai: 'right', Bangalore: 'left', Kolkata: 'right' };
    let globeT = 0;               // 0 = whole globe, 1 = zoomed on India
    let globeAnim = null;
    let globeAutoZoomDone = false;

    function currentGlobeViewBox() {
      const a = GLOBE_VIEWS.globe, b = GLOBE_VIEWS.india, t = globeT;
      const l = (p, q) => p + (q - p) * t;
      return `${l(a.x, b.x)} ${l(a.y, b.y)} ${l(a.w, b.w)} ${l(a.h, b.h)}`;
    }

    function applyGlobeView(t) {
      globeT = t;
      const svg = document.getElementById('globeSvg');
      if (!svg) return;
      const vb = currentGlobeViewBox();
      svg.setAttribute('viewBox', vb);
      const vbH = parseFloat(vb.split(' ')[3]);
      // pins keep a steady size on screen; they are drawn smaller while the whole globe is shown
      const scale = (vbH / 355) * (0.42 + 0.58 * t);
      svg.querySelectorAll('[data-globe-label]').forEach(el => { el.style.opacity = String(Math.max(0, 1 - t * 2.2)); });
      svg.querySelectorAll('[data-pin]').forEach(g => {
        const m = /translate\(([^ ]+) ([^)]+)\)/.exec(g.getAttribute('transform'));
        g.setAttribute('transform', `translate(${m[1]} ${m[2]}) scale(${scale})`);
        g.querySelectorAll('[data-pin-detail]').forEach(el => { el.style.opacity = t > 0.6 ? '1' : '0'; });
      });
    }

    function animateGlobeTo(target) {
      if (globeAnim) cancelAnimationFrame(globeAnim);
      const start = globeT, t0 = performance.now(), dur = 1100;
      const step = now => {
        const p = Math.min(1, (now - t0) / dur);
        const eased = p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2;
        applyGlobeView(start + (target - start) * eased);
        if (p < 1) globeAnim = requestAnimationFrame(step); else { globeAnim = null; updateGlobeButton(); }
      };
      globeAnim = requestAnimationFrame(step);
    }

    function toggleGlobeZoom() {
      globeAutoZoomDone = true;
      animateGlobeTo(globeT > 0.5 ? 0 : 1);
    }

    function updateGlobeButton() {
      const btn = document.getElementById('globeZoomBtn');
      if (btn) btn.innerHTML = globeT > 0.5
        ? '<i class="fa-solid fa-earth-asia"></i> Show globe'
        : '<i class="fa-solid fa-magnifying-glass-plus"></i> Zoom to India';
    }

    function showMapTooltip(event, city, count, topScam) {
      const tooltip = document.getElementById('mapTooltip');
      const wrapper = document.getElementById('indiaMapWrapper');
      if (!tooltip || !wrapper) return;

      document.getElementById('tooltipCityName').textContent = `${city}, India`;
      document.getElementById('tooltipCaseCount').textContent = `${count} Scam Cases Reported`;
      document.getElementById('tooltipTopScam').textContent = `Main Scam: ${topScam}`;
      tooltip.classList.remove('hidden');

      const wRect = wrapper.getBoundingClientRect();
      const pRect = event.currentTarget.getBoundingClientRect();
      const pxX = pRect.left + pRect.width / 2 - wRect.left;
      const pxY = pRect.top - wRect.top;

      tooltip.style.left = `${Math.min(wRect.width - 195, Math.max(8, pxX - 90))}px`;
      tooltip.style.top = `${Math.max(6, pxY - 92)}px`;
    }

    function hideMapTooltip() {
      const tooltip = document.getElementById('mapTooltip');
      if (tooltip) tooltip.classList.add('hidden');
    }

    function filterByCity(cityName) {
      if (dashboardState.selectedCity === cityName) {
        clearDashboardFilter();
        return;
      }
      dashboardState.selectedCity = cityName;
      document.getElementById('activeFilterBadge').classList.remove('hidden');
      document.getElementById('activeFilterLabel').textContent = `City: ${cityName}`;
      document.getElementById('resetMapBtn').classList.remove('hidden');
      loadDashboard(cityName);
    }

    function clearDashboardFilter() {
      dashboardState.selectedCity = null;
      document.getElementById('activeFilterBadge').classList.add('hidden');
      document.getElementById('resetMapBtn').classList.add('hidden');
      loadDashboard(null);
    }

    // =========================================================================
    // 6. PLOTLY CHARTS ON CRISP WHITE BACKGROUNDS & DASHBOARD RENDERING
    // =========================================================================
    function updateTakeaway() {
      const d = dashboardState;
      const total = Math.max(1, d.totalCases);
      const payPct = Math.round((d.paymentRequestedCases / total) * 100);
      const topPlatform = d.platforms.length ? d.platforms[0].label : 'WhatsApp';
      const atRisk = d.victims
        .filter(v => v.label === 'Job Seekers' || v.label === 'Students')
        .reduce((sum, v) => sum + v.count, 0);
      const victimPct = Math.round((atRisk / total) * 100);
      document.getElementById('tkPaymentPct').textContent = payPct;
      document.getElementById('tkTopPlatform').textContent = topPlatform;
      document.getElementById('tkVictimPct').textContent = victimPct;

      const hubs = [...(d.allCities || [])].slice(0, 3).map(c => c.city).join(', ');
      document.getElementById('kpiTopHubs').textContent = 'Top hubs: ' + (hubs || '–');
    }

    function renderDashboard() {
      const d = dashboardState;
      const paymentPct = Math.round((d.paymentRequestedCases / Math.max(1, d.totalCases)) * 100);

      document.getElementById('kpiTotalCases').textContent = d.totalCases;
      document.getElementById('kpiCitiesCovered').textContent = d.citiesCovered;
      document.getElementById('kpiAmountLost').textContent = `₹${d.amountLost.toLocaleString('en-IN')}`;
      document.getElementById('kpiPaymentCount').textContent = d.paymentRequestedCases;
      document.getElementById('kpiPaymentPct').textContent = `${paymentPct}%`;
      document.getElementById('navCaseBadge').textContent = d.globalTotal ?? d.totalCases;
      updateTakeaway();

      const plotConfig = { displayModeBar: false, responsive: true };

      // 1. Horizontal Bar: Top Scam Types (Royal-to-Sky Blue Palette on White)
      const sortedScams = [...dashboardState.scamTypes].reverse();
      Plotly.newPlot('chartTopScamTypes', [{
        type: 'bar',
        orientation: 'h',
        x: sortedScams.map(s => s.count),
        y: sortedScams.map(s => s.label),
        text: sortedScams.map(s => ` ${s.count}`),
        textposition: 'outside',
        textfont: { family: 'Inter, sans-serif', size: 12, color: '#0F172A', weight: 700 },
        marker: {
          color: ['#60A5FA', '#3B82F6', '#2563EB', '#1D4ED8', '#0F296B'],
          line: { width: 0 }
        },
        hovertemplate: '<b>%{y}</b><br>Cases: %{x}<extra></extra>'
      }], {
        margin: { l: 128, r: 34, t: 8, b: 18 },
        paper_bgcolor: '#FFFFFF',
        plot_bgcolor: '#FFFFFF',
        xaxis: { visible: false, range: [0, Math.max(...sortedScams.map(s => s.count)) * 1.24] },
        yaxis: { tickfont: { family: 'Inter, sans-serif', size: 11.5, color: '#1E293B' } }
      }, plotConfig);

      // 2. Donut/Pie Chart: Victim Type Breakdown on Crisp White
      Plotly.newPlot('chartVictimBreakdown', [{
        type: 'pie',
        hole: 0.44,
        labels: dashboardState.victims.map(v => v.label),
        values: dashboardState.victims.map(v => v.count),
        textinfo: 'percent',
        textfont: { family: 'Inter, sans-serif', size: 12, color: '#FFFFFF', weight: 700 },
        marker: {
          colors: ['#0F296B', '#2563EB', '#0284C7', '#6366F1'],
          line: { color: '#FFFFFF', width: 2.5 }
        },
        hovertemplate: '<b>%{label}</b><br>Share: %{percent}<extra></extra>'
      }], {
        margin: { l: 10, r: 10, t: 10, b: 10 },
        paper_bgcolor: '#FFFFFF',
        showlegend: true,
        legend: {
          orientation: 'v',
          x: 1.0,
          y: 0.5,
          font: { family: 'Inter, sans-serif', size: 11.5, color: '#0F172A' }
        }
      }, plotConfig);

      // 3. Horizontal Bar: Common Platforms Used on Crisp White
      const sortedPlatforms = [...dashboardState.platforms].reverse();
      Plotly.newPlot('chartPlatformsUsed', [{
        type: 'bar',
        orientation: 'h',
        x: sortedPlatforms.map(p => p.count),
        y: sortedPlatforms.map(p => p.label),
        text: sortedPlatforms.map(p => ` ${p.count}`),
        textposition: 'outside',
        textfont: { family: 'Inter, sans-serif', size: 12, color: '#0F172A', weight: 700 },
        marker: {
          color: ['#38BDF8', '#0284C7', '#1D4ED8', '#0F296B']
        },
        hovertemplate: '<b>%{y}</b><br>Scam Reports: %{x}<extra></extra>'
      }], {
        margin: { l: 82, r: 34, t: 8, b: 16 },
        paper_bgcolor: '#FFFFFF',
        plot_bgcolor: '#FFFFFF',
        xaxis: { visible: false, range: [0, Math.max(...sortedPlatforms.map(p => p.count)) * 1.25] },
        yaxis: { tickfont: { family: 'Inter, sans-serif', size: 12, color: '#1E293B' } }
      }, plotConfig);

      // 4. Line/Area Chart: Monthly Trend of Cases on Crisp White
      Plotly.newPlot('chartMonthlyTrend', [{
        type: 'scatter',
        mode: 'lines+markers',
        x: dashboardState.monthlyTrend.map(m => m.month),
        y: dashboardState.monthlyTrend.map(m => m.cases),
        fill: 'tozeroy',
        fillcolor: 'rgba(37, 99, 235, 0.12)',
        line: { color: '#1D4ED8', width: 3, shape: 'spline' },
        marker: { color: '#0F296B', size: 8, line: { color: '#FFFFFF', width: 2 } },
        hovertemplate: '<b>%{x}</b><br>Scam Cases: %{y}<extra></extra>'
      }], {
        margin: { l: 30, r: 14, t: 12, b: 28 },
        paper_bgcolor: '#FFFFFF',
        plot_bgcolor: '#FFFFFF',
        xaxis: {
          showgrid: false,
          tickfont: { family: 'Inter, sans-serif', size: 11, color: '#475569' }
        },
        yaxis: {
          gridcolor: '#F1F5F9',
          zeroline: false,
          tickfont: { family: 'Inter, sans-serif', size: 11, color: '#475569' }
        }
      }, plotConfig);

      // 5. Render Exact India Map & Recent Scam Cases Table
      renderIndiaMap();
      renderRecentCasesTable();
    }

    function renderRecentCasesTable() {
      const tbody = document.getElementById('recentCasesTableBody');
      const query = (document.getElementById('caseSearchInput')?.value || '').toLowerCase().trim();

      const filtered = dashboardState.recentCases.filter(row => {
        const matchesCity = !dashboardState.selectedCity || row.city.toLowerCase() === dashboardState.selectedCity.toLowerCase();
        const matchesQuery = !query ||
          row.company.toLowerCase().includes(query) ||
          row.city.toLowerCase().includes(query) ||
          row.type.toLowerCase().includes(query) ||
          row.platform.toLowerCase().includes(query);
        return matchesCity && matchesQuery;
      });

      if (filtered.length === 0) {
        tbody.innerHTML = `
          <tr>
            <td colspan="7" class="py-8 text-center text-xs sm:text-sm text-slate-500 bg-white">
              No scam reports match your current filter. Click <strong class="text-royal-700">"Show All"</strong> to reset filters.
            </td>
          </tr>`;
        return;
      }

      tbody.innerHTML = filtered.map((row, idx) => {
        const riskBadge = row.risk >= 85
          ? 'bg-rose-50 text-rose-700 border-rose-200'
          : row.risk >= 60
            ? 'bg-amber-50 text-amber-800 border-amber-200'
            : 'bg-emerald-50 text-emerald-700 border-emerald-200';

        return `
          <tr onclick="openCaseModal(${idx})" class="${idx % 2 === 1 ? 'bg-slate-50/70' : 'bg-white'} hover:bg-royal-50/80 transition cursor-pointer">
            <td class="py-3 px-4 font-medium text-slate-600 whitespace-nowrap">${row.date}</td>
            <td class="py-3 px-4 font-bold text-navy-950">
              <i class="fa-solid fa-location-dot text-royal-600 mr-1.5 text-xs"></i>${esc(row.city)}
            </td>
            <td class="py-3 px-4 font-semibold text-slate-800">${esc(row.company)}</td>
            <td class="py-3 px-4">
              <span class="px-2.5 py-1 rounded-lg text-xs font-bold bg-royal-50 text-royal-800 border border-royal-100">
                ${esc(row.type)}
              </span>
            </td>
            <td class="py-3 px-4 text-slate-600 font-medium">${esc(row.platform)}</td>
            <td class="py-3 px-4 text-center">
              <span class="inline-block px-2.5 py-0.5 rounded-full text-xs font-extrabold border ${riskBadge}">
                ${row.risk}%
              </span>
            </td>
            <td class="py-3 px-4 text-right">
              <button type="button" class="text-xs font-bold text-royal-700 hover:text-navy-950 underline">
                Why Flagged?
              </button>
            </td>
          </tr>
        `;
      }).join('');

      window._currentFilteredCases = filtered;
    }

    function openCaseModal(index) {
      const row = (window._currentFilteredCases || dashboardState.recentCases)[index];
      if (!row) return;
      document.getElementById('modalCompanyTitle').textContent = row.company;
      document.getElementById('modalCity').textContent = row.city;
      document.getElementById('modalPlatform').textContent = row.platform;
      document.getElementById('modalRisk').textContent = `${row.risk}% Fraud Risk`;
      document.getElementById('modalReasonText').textContent = row.reason;
      document.getElementById('caseDetailModal').classList.remove('hidden');
    }

    function closeCaseModal() {
      document.getElementById('caseDetailModal').classList.add('hidden');
    }

    // =========================================================================
    // 7. UTILITIES (TOAST & CLIPBOARD)
    // =========================================================================
    let toastTimer = null;
    function showToast(title, message) {
      const banner = document.getElementById('toastBanner');
      document.getElementById('toastTitle').textContent = title;
      document.getElementById('toastMessage').textContent = message;
      banner.classList.remove('hidden');
      if (toastTimer) clearTimeout(toastTimer);
      toastTimer = setTimeout(() => {
        banner.classList.add('hidden');
      }, 4200);
    }

    function copyCodeBlock(elementId, label) {
      const codeEl = document.getElementById(elementId);
      if (!codeEl) return;
      const tempArea = document.createElement('textarea');
      tempArea.value = codeEl.innerText;
      document.body.appendChild(tempArea);
      tempArea.select();
      document.execCommand('copy');
      document.body.removeChild(tempArea);
      showToast('Copied!', `${label} copied to your clipboard.`);
    }

    window.addEventListener('DOMContentLoaded', () => {
      loadDashboard();
      document.getElementById('jobTextInput').value = sampleOffers.whatsapp;
    });
  
