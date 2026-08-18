const $ = (id) => document.getElementById(id);

function colorClass(n){if(n<=10)return'c1';if(n<=20)return'c2';if(n<=30)return'c3';if(n<=40)return'c4';return'c5';}

function setTheme(){
  const root = document.documentElement;
  const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
  root.setAttribute('data-theme', next);
  $('themeBtn').textContent = next === 'dark' ? '라이트모드' : '다크모드';
}

function renderSummary(summary){
  $('summaryGrid').innerHTML = `
    <div class="summary-card"><span>최신 회차</span><strong>${summary.latestRound ?? '-'}</strong></div>
    <div class="summary-card"><span>수집 회차 수</span><strong>${summary.drawCount ?? '-'}</strong></div>
    <div class="summary-card"><span>최근 추첨일</span><strong>${summary.latestDate ?? '-'}</strong></div>
    <div class="summary-card"><span>상위 출현 번호</span><strong>${(summary.topNumbers||[]).slice(0,3).map(x=>x.number).join(', ') || '-'}</strong></div>
  `;
  $('summaryMeta').textContent = `${summary.latestRound ?? '-'}회 기준 최근 ${summary.drawCount ?? '-'}회 분석`;
  $('latestText').textContent = `상위 출현 번호: ${(summary.topNumbers||[]).map(x=>`${x.number}번(${x.count}회)`).join(', ')}`;
  $('historyBody').innerHTML = (summary.latestDraws || []).map(d => `<tr><td>${d.round}회</td><td>${d.date}</td><td>${d.nums.join(', ')}</td><td>${d.bonus}</td></tr>`).join('');
}

function renderResults(data){
  $('resultMeta').textContent = `${data.input.birthDate} 기준 ${data.input.styleLabel} 5세트를 생성했습니다.`;
  $('noticeBox').textContent = data.disclaimer;
  $('sets').innerHTML = data.results.map((row, idx) => `
    <div class="set">
      <div class="set-head"><strong>추천 ${idx+1}</strong><span class="badge">${row.styleLabel}</span></div>
      <div class="balls">${row.numbers.map(n=>`<div class="ball ${colorClass(n)}">${n}</div>`).join('')}</div>
      <div class="reason">${row.reason}</div>
    </div>
  `).join('');
  renderSummary(data.drawSummary);
}

async function loadSummary(){
  const res = await fetch('/api/summary');
  const data = await res.json();
  renderSummary(data);
}

async function generate(){
  const payload = {
    birthDate: $('birthDate').value,
    style: $('styleType').value,
    fixedNumbers: $('fixedNumbers').value,
    excludedNumbers: $('excludedNumbers').value,
    avoidRecent: $('avoidRecent').checked,
    enforceBalance: $('enforceBalance').checked,
  };
  const res = await fetch('/api/recommend', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(payload)
  });
  const data = await res.json();
  if (!res.ok) {
    alert(data.error || '추천 생성 중 오류가 발생했습니다.');
    return;
  }
  renderResults(data);
}

async function copyResults(){
  const cards = [...document.querySelectorAll('.set')].map(card => card.innerText.replace(/\n+/g, ' / '));
  if (!cards.length) return;
  await navigator.clipboard.writeText(cards.join('\n'));
  alert('결과를 복사했습니다.');
}

$('themeBtn').addEventListener('click', setTheme);
$('generateBtn').addEventListener('click', generate);
$('rerollBtn').addEventListener('click', generate);
$('reloadSummaryBtn').addEventListener('click', loadSummary);
$('copyBtn').addEventListener('click', copyResults);
loadSummary();
generate();
