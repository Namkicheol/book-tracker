/**
 * 맘스북스 — Share/Ranking page
 *
 * 엄마들 자극용 독서 랭킹 시스템
 */

(function () {
  'use strict';

  let currentTab = 'all';
  let notifications = [];

  // ── 뱃지 정의 ────────────────────────────────────────────────
  const BADGES = [
    { id: 'streak3', emoji: '🔥', name: '3일 연속', condition: (stats) => stats.streak >= 3 },
    { id: 'streak7', emoji: '💪', name: '일주일 완주', condition: (stats) => stats.streak >= 7 },
    { id: 'streak30', emoji: '👑', name: '한달 연속', condition: (stats) => stats.streak >= 30 },
    { id: 'books10', emoji: '📚', name: '10권 달성', condition: (stats) => stats.total >= 10 },
    { id: 'books50', emoji: '🎓', name: '50권 달성', condition: (stats) => stats.total >= 50 },
    { id: 'books100', emoji: '💎', name: '100권 독파', condition: (stats) => stats.total >= 100 },
    { id: 'goal', emoji: '🎯', name: '목표 달성', condition: (stats) => stats.monthBooks >= stats.goalTarget },
    { id: 'weekly', emoji: '📖', name: '매주 독서', condition: (stats) => stats.weeksInRow >= 4 },
  ];

  // ── 알림 생성 (듀오링고 스타일) ─────────────────────────────
  function generateNotifications() {
    notifications = [];
    const now = Date.now();

    // 1. Streak 격려
    if (myStats.streak >= 3) {
      notifications.push({
        id: 'streak',
        icon: '🔥',
        text: `${myStats.streak}일 연속 독서 중! 대단해요!`,
        time: '방금 전',
        unread: true,
        timestamp: now,
      });
    } else if (myStats.streak === 0) {
      const lastRead = localStorage.getItem('lastReadDate');
      if (lastRead) {
        notifications.push({
          id: 'streak_broken',
          icon: '💔',
          text: '연속 독서 기록이 끊겼어요. 오늘 한 권 읽어볼까요?',
          time: '내 독서 기록',
          unread: true,
          timestamp: now - 3600000,
        });
      }
    }

    // 3. 목표 진행
    const percent = Math.round((myStats.monthBooks / myStats.goalTarget) * 100);
    if (percent >= 80 && percent < 100) {
      notifications.push({
        id: 'goal_near',
        icon: '🎯',
        text: `목표까지 ${myStats.goalTarget - myStats.monthBooks}권 남았어요! 거의 다 왔어요!`,
        time: '내 독서 기록',
        unread: false,
        timestamp: now - 5 * 3600000,
      });
    } else if (percent >= 100) {
      notifications.push({
        id: 'goal_done',
        icon: '🎉',
        text: '이번 달 목표를 달성했어요! 축하합니다!',
        time: '내 독서 기록',
        unread: true,
        timestamp: now - 12 * 3600000,
      });
    }

    // 5. 뱃지 획득
    const newBadges = BADGES.filter(b => b.condition(myStats)).slice(0, 1);
    if (newBadges.length > 0) {
      notifications.push({
        id: 'badge_new',
        icon: newBadges[0].emoji,
        text: `달성한 뱃지: "${newBadges[0].name}"`,
        time: '내 독서 기록',
        unread: false,
        timestamp: now - 2 * 24 * 3600000,
      });
    }

    // 배지 업데이트
    const unreadCount = notifications.filter(n => n.unread).length;
    const badge = document.getElementById('notificationBadge');
    if (badge) {
      if (unreadCount > 0) {
        badge.textContent = unreadCount;
        badge.style.display = 'flex';
      } else {
        badge.style.display = 'none';
      }
    }
  }

  // ── 격려 체크 (듀오링고 스타일 팝업) ──────────────────────────
  function checkEncouragement() {
    const lastEncouragement = localStorage.getItem('lastEncouragement');
    const now = Date.now();

    // 하루에 한 번만 표시
    if (lastEncouragement && now - parseInt(lastEncouragement) < 24 * 60 * 60 * 1000) {
      return;
    }

    // 조건별 격려 메시지
    let encouragement = null;

    if (myStats.streak === 0 && myStats.total > 5) {
      encouragement = {
        icon: '📚',
        title: '오늘도 한 권!',
        message: '연속 독서 기록을 다시 시작해보세요.\n작은 한 권이 큰 변화를 만듭니다!',
      };
    } else if (myStats.streak >= 7) {
      encouragement = {
        icon: '🔥',
        title: '놀라워요!',
        message: `${myStats.streak}일 연속 독서 중!\n이 기록을 계속 이어가보세요!`,
      };
    } else if (myStats.monthBooks >= myStats.goalTarget) {
      encouragement = {
        icon: '🎉',
        title: '목표 달성!',
        message: '이번 달 목표를 완료했어요!\n새로운 목표를 설정해보시겠어요?',
      };
    } else if (myStats.weekBooks === 0 && myStats.total > 0) {
      encouragement = {
        icon: '💪',
        title: '이번 주는 어떠세요?',
        message: '아직 이번 주에 읽은 책이 없어요.\n짧은 책 한 권으로 시작해보세요!',
      };
    }

    if (encouragement) {
      setTimeout(() => showEncouragementPopup(encouragement), 1000);
      localStorage.setItem('lastEncouragement', now.toString());
    }
  }

  function showEncouragementPopup(data) {
    if (document.querySelector('.friend-modal')) return;
    const overlay = document.createElement('div');
    overlay.className = 'friend-modal';
    overlay.innerHTML = `
      <div class="encouragement-popup">
        <div class="encouragement-icon">${escapeHtml(data.icon)}</div>
        <div class="encouragement-title">${escapeHtml(data.title)}</div>
        <div class="encouragement-message">${escapeHtml(data.message)}</div>
        <button class="encouragement-btn">좋아요!</button>
      </div>
    `;

    document.body.appendChild(overlay);

    const btn = overlay.querySelector('.encouragement-btn');
    btn.addEventListener('click', () => overlay.remove());
    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) overlay.remove();
    });
  }

  // ── Boot ─────────────────────────────────────────────────────
  document.addEventListener('DOMContentLoaded', init);

  function init() {
    document.getElementById('feedSearch')?.addEventListener('input',()=>{feedLimit=6;renderFeedCards();});
    document.getElementById('feedMore')?.addEventListener('click',()=>{feedLimit+=6;renderFeedCards();});
    renderExampleLibraries();
    loadProfile();
    calculateMyStats();
    generateNotifications();
    renderGoal();
    renderBadges();
    renderRanking();
    wireEvents();
    wireAuth();
    checkEncouragement();
  }

  // ── 짧은 ID — UUID 앞 6자, 닉네임 미설정 시 표시용 ──────────────
  function shortId(uuid) {
    if (!uuid) return '????';
    return String(uuid).replace(/-/g, '').slice(0, 6).toUpperCase();
  }

  let publicLibraryRequest = 0;
  const EXAMPLE_LIBRARIES = window.COMMUNITY_SHELVES || [];
  let publicFeed = [];
  let feedLimit = 6;
  function clearPublicLibraryViews() {
    document.querySelectorAll('.public-library-modal').forEach(modal => modal._close ? modal._close() : modal.remove());
  }
  async function publicViewer() {
    const user = await window.SB.getUser();
    if (!user) return null;
    const profile = await window.SB.getProfile(user.id);
    const current = await window.SB.getUser();
    if (!current || current.id !== user.id || !profile || profile.id !== user.id || profile.library_public !== true) return null;
    return user;
  }
  function showPrivateLibraryNotice(list) {
    publicFeed = [];
    const more = document.getElementById('feedMore'); if (more) more.hidden = true;
    clearPublicLibraryViews();
    list.textContent = '내 서재를 공개한 회원만 다른 회원의 공개 서재를 볼 수 있어요. 비공개 상태에서는 볼 수 없습니다.';
    const settings = document.createElement('a');settings.href='settings.html';settings.textContent='서재 공개 설정하기';list.appendChild(settings);
  }
  if (window.addEventListener) {
    window.addEventListener('focus', renderPublicLibraries);
    window.addEventListener('profile-visibility-change', renderPublicLibraries);
    window.addEventListener('storage', event => { if (!event.key || /profileLibraryPublic|profilePrivacy/.test(event.key)) renderPublicLibraries(); });
  }

  // 공개에 동의한 서재만 서버의 제한된 조회 함수로 읽는다.
  async function renderPublicLibraries() {
    const list = document.getElementById('rankList');
    if (!list) return;
    const request = ++publicLibraryRequest;
    publicFeed = [];feedLimit = 6;
    const more = document.getElementById('feedMore');if(more)more.hidden=true;
    const status = document.getElementById('feedStatus');if(status)status.textContent='';
    clearPublicLibraryViews();
    list.textContent = '공개 서재를 불러오는 중이에요…';
    if (!window.SB || !window.SB.enabled) {
      list.textContent = '공개 서재 연결을 준비 중이에요. 내 독서 기록은 이 기기에 안전하게 남아 있어요.';
      return;
    }
    try {
      if (!await window.SB.getUser()) {
        list.textContent = '로그인 후 내 서재를 공개하면 다른 회원의 공개 서재도 볼 수 있어요.';
        const login = document.createElement('button'); login.type = 'button'; login.textContent = '로그인';
        login.addEventListener('click', showLoginPicker); list.appendChild(login); return;
      }
      const viewer = await publicViewer();
      if (request !== publicLibraryRequest) return;
      if (!viewer) { showPrivateLibraryNotice(list); return; }
      const city = currentTab === 'region' ? localStorage.getItem('profileCity') : '';
      if (currentTab === 'region' && !city) {
        list.textContent = '동네 서재를 보려면 프로필에서 시·도를 선택해 주세요. 지역 입력은 선택이에요.';
        return;
      }
      const libraries = await window.SB.getPublicLibraryFeed(city || null,
        currentTab === 'region' ? localStorage.getItem('profileDistrict') || null : null);
      if (request !== publicLibraryRequest) return;
      const stillPublic = await publicViewer();
      if (request !== publicLibraryRequest) return;
      if (!stillPublic || stillPublic.id !== viewer.id) { showPrivateLibraryNotice(list); return; }
      publicFeed = libraries.filter(library => library.owner_id !== viewer.id);
      feedLimit = 6;
      renderFeedCards();
    } catch (e) {
      if (request !== publicLibraryRequest) return;
      clearPublicLibraryViews();
      list.textContent = '공개 서재를 연결하지 못했어요. 잠시 후 다시 시도해 주세요.';
      const retry = document.createElement('button');
      retry.type = 'button'; retry.textContent = '다시 시도';
      retry.addEventListener('click', renderPublicLibraries); list.appendChild(retry);
    }
  }

  function feedMatches() {
    const query = (document.getElementById('feedSearch')?.value || '').trim().toLocaleLowerCase();
    return publicFeed.filter(library => !query || (library.nickname || '서재 #' + shortId(library.owner_id)).toLocaleLowerCase().includes(query));
  }
  function coverMarkup(book) {
    const src = /^https?:\/\//.test(book.thumbnail || '') && !/noimg|no_image/i.test(book.thumbnail) ? book.thumbnail.replace(/^http:/,'https:') : '';
    return src ? `<img src="${escapeAttr(src)}" alt="" loading="lazy" onerror="this.replaceWith(Object.assign(document.createElement('span'),{className:'feed-cover-empty',textContent:'📖'}))">` : '<span class="feed-cover-empty" aria-hidden="true">📖</span>';
  }
  async function openFeedBook(book, example = false) {
    try {
      if (!example && !await publicViewer()) { renderPublicLibraries(); return; }
      window.BookPreview?.show(book, {mode:'recommend'});
    } catch (_) { showToast('공개 설정을 확인하지 못했어요. 다시 시도해 주세요.'); }
  }
  function renderExampleLibraries() {
    const list = document.getElementById('exampleLibraries');if(!list)return;
    list.innerHTML='';
    EXAMPLE_LIBRARIES.forEach(library=>{
      const card=document.createElement('article');card.className='neighbor-card';
      card.innerHTML=`<header class="neighbor-top"><span class="neighbor-avatar" aria-hidden="true">📖</span><div><h3>${escapeHtml(library.title)}</h3><p>책 ${library.books.length}권</p></div></header><div class="neighbor-covers">${library.books.slice(0,3).map((book,index)=>`<button type="button" data-example-book="${index}" aria-label="${escapeAttr(book.title)} 자세히 보기">${coverMarkup(book)}<span>${escapeHtml(book.title)}</span></button>`).join('')}</div><button type="button" class="neighbor-open">책장 전체 보기 →</button>`;
      card.querySelectorAll('[data-example-book]').forEach(button=>button.addEventListener('click',()=>openFeedBook(library.books[Number(button.dataset.exampleBook)],true)));
      card.querySelector('.neighbor-open').addEventListener('click',()=>showPublicLibrary(library,true));
      list.appendChild(card);
    });
  }

  function renderFeedCards() {
    const list = document.getElementById('rankList');
    if (!list) return;
    const matches = feedMatches();
    list.innerHTML = '';
    if (!matches.length) list.textContent = publicFeed.length ? '다른 이웃 별명으로 찾아보세요.' : '아직 이곳에 공개한 서재가 없어요. 첫 책장을 기다리고 있어요.';
    matches.slice(0,feedLimit).forEach(library => {
      const card = document.createElement('article');card.className = 'neighbor-card';
      const name = library.nickname || '서재 #' + shortId(library.owner_id);
      const books = (library.books || []).slice(0,3);
      card.innerHTML = `<header class="neighbor-top"><span class="neighbor-avatar" aria-hidden="true">📚</span><div><h3>${escapeHtml(name)}</h3><p>${escapeHtml([library.city,library.district].filter(Boolean).join(' ') || '지역 미선택')} · 서재 ${Number(library.book_count) || 0}권</p></div></header><div class="neighbor-covers">${books.map((book,index)=>`<button type="button" data-feed-book="${index}" aria-label="${escapeAttr(book.title || '책')} 자세히 보기">${coverMarkup(book)}<span>${escapeHtml(book.title || '')}</span></button>`).join('') || '<p class="neighbor-empty">새 책이 꽂히길 기다리는 책장이에요.</p>'}</div><button type="button" class="neighbor-open">${escapeHtml(name)}님의 서재 보기 <span aria-hidden="true">→</span></button>`;
      card.querySelectorAll('[data-feed-book]').forEach(button => button.addEventListener('click',()=>openFeedBook(books[Number(button.dataset.feedBook)])));
      card.querySelector('.neighbor-open').addEventListener('click',()=>showPublicLibrary(library));
      list.appendChild(card);
    });
    const more=document.getElementById('feedMore');if(more)more.hidden=matches.length<=feedLimit;
    const status=document.getElementById('feedStatus');if(status)status.textContent=matches.length ? `${matches.length}개의 이웃 서재` : '';
  }

  async function showPublicLibrary(library, example = false) {
    const modal = document.createElement('div');
    modal.className = example ? 'friend-modal example-library-modal' : 'friend-modal public-library-modal';
    modal.innerHTML = `<div class="friend-modal-content" role="dialog" aria-modal="true" aria-labelledby="neighborLibraryTitle"><div class="friend-modal-header"><h2 id="neighborLibraryTitle">${escapeHtml(library.title || library.nickname || '서재 #' + shortId(library.owner_id))}</h2><button type="button" aria-label="닫기">✕</button></div><div class="public-library-books" aria-live="polite">책을 불러오는 중이에요…</div></div>`;
    const returnFocus = document.activeElement;
    const close = () => { modal.remove(); document.removeEventListener('keydown', keydown); returnFocus?.focus(); };
    modal._close = close;
    const keydown = event => { if(document.body.classList.contains('preview-open'))return; if(event.key==='Escape'){event.preventDefault();close();} if(event.key==='Tab'){const buttons=[...modal.querySelectorAll('button')];if(event.shiftKey && document.activeElement===buttons[0]){event.preventDefault();buttons.at(-1)?.focus();}else if(!event.shiftKey && document.activeElement===buttons.at(-1)){event.preventDefault();buttons[0]?.focus();}} };
    document.addEventListener('keydown',keydown);
    modal.querySelector('button').addEventListener('click', close);
    modal.addEventListener('click', e => { if (e.target === modal) close(); });
    document.body.appendChild(modal);
    modal.querySelector('button').focus();
    const content = modal.querySelector('.public-library-books');
    try {
      const viewer = example ? null : await publicViewer();
      if (!example && !viewer) { close(); renderPublicLibraries(); return; }
      const books = example ? library.books : await window.SB.getPublicLibraryBooks(library.owner_id);
      const stillPublic = example ? null : await publicViewer();
      if ((!example && (!stillPublic || stillPublic.id !== viewer.id)) || !modal.isConnected) { close(); renderPublicLibraries(); return; }
      content.textContent = '';
      if (!books.length) content.textContent = '아직 공유한 책이 없거나 비공개로 전환된 서재예요.';
      books.forEach(book => {
        const row = document.createElement('button');row.type='button';row.className='neighbor-book-row';
        row.innerHTML=`${coverMarkup(book)}<span><strong>${escapeHtml(book.title || '')}</strong><small>${escapeHtml((book.authors || []).join(', '))}</small></span><span aria-hidden="true">›</span>`;
        row.addEventListener('click',()=>openFeedBook(book,example));content.appendChild(row);
      });
    } catch (e) { content.textContent = '서재를 불러오지 못했어요. 닫은 뒤 다시 시도해 주세요.'; }
  }

  // ── Auth (Supabase) ─────────────────────────────────────────
  // 비로그인 상태도 정상 동작 — 로그인은 랭킹/소셜 기능 활성화용
  function wireAuth() {
    if (!window.SB || !window.SB.enabled) {
      // Supabase 비활성: 로그인 버튼 자체를 숨김
      const btn = document.getElementById('authBtn');
      if (btn) btn.style.display = 'none';
      return;
    }

    refreshAuthUI();

    const btn = document.getElementById('authBtn');
    if (btn) btn.addEventListener('click', onAuthBtnClick);

    window.SB.onAuthChange(async (event, session) => {
      // SIGNED_IN: 새 OAuth 흐름 직후 / INITIAL_SESSION: 페이지 로드 시 세션 복원
      // 둘 다 sync 한 번 돌려서 다른 기기에서 변경된 프로필 가져오기
      if ((event === 'SIGNED_IN' || event === 'INITIAL_SESSION') && session) {
        if (window.Sync) {
          const row = await window.Sync.syncProfileOnSignIn();
          if (row) {
            loadProfile();
            myStats.goalTarget = row.monthly_goal || myStats.goalTarget;
            renderGoal();
          }
        }
        if (event === 'SIGNED_IN') showToast('✅ 로그인 완료');
        renderPublicLibraries();
      }
      if (event === 'SIGNED_OUT') {
        showToast('로그아웃 되었어요');
        renderPublicLibraries();
      }
      refreshAuthUI();
    });
  }

  async function refreshAuthUI() {
    const btn = document.getElementById('authBtn');
    if (!btn) return;
    const sess = await window.SB.getSession();
    const user = sess && sess.user ? sess.user : null;
    if (user) {
      btn.title = '로그아웃';
      btn.innerHTML = `
        <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
          <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>
        </svg>`;
    } else {
      btn.title = '로그인';
      btn.innerHTML = `
        <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
          <path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/><polyline points="10 17 15 12 10 7"/><line x1="15" y1="12" x2="3" y2="12"/>
        </svg>`;
    }
  }

  async function onAuthBtnClick() {
    const sess = await window.SB.getSession();
    if (sess && sess.user) {
      if (confirm('로그아웃 하시겠어요?')) await window.SB.signOut();
      return;
    }
    showLoginPicker();
  }

  function showLoginPicker() {
    if (window.AuthUI && window.AuthUI.showLoginPicker) {
      window.AuthUI.showLoginPicker();
    }
  }

  // ── 프로필 로드 ──────────────────────────────────────────────
  function loadProfile() {
    const avatar = localStorage.getItem('profileAvatar') || '👩';
    const name = localStorage.getItem('profileName') || '책읽는엄마';
    const grade = '';
    const region = [localStorage.getItem('profileCity'), localStorage.getItem('profileDistrict')].filter(Boolean).join(' ');

    if (window.setAvatarEl) {
      window.setAvatarEl(document.getElementById('profileAvatar'), avatar);
    } else {
      document.getElementById('profileAvatar').textContent = avatar;
    }
    document.getElementById('profileName').textContent = name;
    document.getElementById('profileGrade').textContent = grade;
    document.getElementById('profileRegion').textContent = region || '지역 선택 안 함';
  }

  // ── 내 통계 계산 (로컬 스토리지에서) ─────────────────────────
  let myStats = {};

  function calculateMyStats() {
    const books = Storage.getAllBooks();
    const now = new Date();
    const weekAgo = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
    const monthAgo = new Date(now.getFullYear(), now.getMonth(), 1);
    const yearAgo = new Date(now.getFullYear(), 0, 1);

    const completed = books.filter(book => !book.status);
    const dated = completed.filter(b => b.readDate && new Date(b.readDate) <= now);
    const thisWeek = dated.filter(b => new Date(b.readDate) >= weekAgo).length;
    const thisMonth = dated.filter(b => new Date(b.readDate) >= monthAgo).length;
    const thisYear = dated.filter(b => new Date(b.readDate) >= yearAgo).length;

    // 연속 독서일 계산
    const streak = calculateStreak(books);

    // 매주 독서 체크
    const weeksInRow = calculateWeeksInRow(books);

    myStats = {
      total: completed.length,
      weekBooks: thisWeek,
      monthBooks: thisMonth,
      yearBooks: thisYear,
      streak,
      weeksInRow,
      goalTarget: parseInt(localStorage.getItem('monthlyGoal') || '20'),
    };

    document.getElementById('statWeek').textContent = thisWeek;
    document.getElementById('statMonth').textContent = thisMonth;
    document.getElementById('statYear').textContent = thisYear;

  }

  function calculateStreak(books) {
    const now = new Date();
    const dated = books.filter(b => !b.status && b.readDate && new Date(b.readDate) <= now);
    if (dated.length === 0) return 0;
    const sorted = dated.map(b => new Date(b.readDate).setHours(0,0,0,0))
      .sort((a, b) => b - a);

    let streak = 1;
    const today = new Date().setHours(0,0,0,0);
    let lastDate = sorted[0];

    if (lastDate < today - 86400000) return 0; // 어제나 오늘 기록 없으면 0

    for (let i = 1; i < sorted.length; i++) {
      const diff = (lastDate - sorted[i]) / 86400000;
      if (diff === 1) {
        streak++;
        lastDate = sorted[i];
      } else if (diff > 1) {
        break;
      }
    }
    return streak;
  }

  function calculateWeeksInRow(books) {
    const now = new Date();
    let weeks = 0;
    for (let i = 0; i < 8; i++) {
      const weekStart = new Date(now.getFullYear(), now.getMonth(), now.getDate() - (i * 7 + 7));
      const weekEnd = new Date(now.getFullYear(), now.getMonth(), now.getDate() - (i * 7));
      const hasBooks = books.some(b => {
        const d = new Date(b.readDate);
        return !b.status && d >= weekStart && d < weekEnd && d <= now;
      });
      if (hasBooks) weeks++;
      else break;
    }
    return weeks;
  }

  // ── 목표 렌더링 ──────────────────────────────────────────────
  function renderGoal() {
    const target = myStats.goalTarget;
    const current = myStats.monthBooks;
    const percent = Math.min(Math.round((current / target) * 100), 100);

    document.getElementById('goalCurrent').textContent = current;
    document.getElementById('goalTarget').textContent = target;
    document.getElementById('goalPercent').textContent = percent + '%';
    document.getElementById('goalFill').style.width = percent + '%';

    const remaining = target - current;
    let message = '';
    if (remaining <= 0) {
      message = '🎉 목표 달성! 축하합니다!';
    } else if (remaining <= 3) {
      message = `🔥 ${remaining}권만 더 읽으면 목표 달성!`;
    } else if (percent >= 80) {
      message = `💪 거의 다 왔어요! ${remaining}권 남았어요!`;
    } else if (percent >= 50) {
      message = `📚 절반 넘었어요! ${remaining}권 더 화이팅!`;
    } else {
      message = `📖 ${remaining}권 남았어요. 천천히 꾸준히!`;
    }
    document.getElementById('goalMessage').textContent = message;
  }

  // ── 뱃지 렌더링 ──────────────────────────────────────────────
  function renderBadges() {
    const grid = document.getElementById('badgesGrid');
    const unlocked = BADGES.filter(b => b.condition(myStats));

    document.getElementById('badgesCount').textContent =
      `${unlocked.length}/${BADGES.length}`;

    grid.innerHTML = BADGES.map(badge => {
      const isUnlocked = unlocked.some(u => u.id === badge.id);
      return `
        <button type="button" class="badge-item ${isUnlocked ? 'unlocked' : 'locked'}"
             data-badge="${badge.id}" aria-label="${badge.name}, ${isUnlocked ? '획득' : '미획득'} 뱃지">
          <span class="badge-emoji">${badge.emoji}</span>
          <span class="badge-name">${badge.name}</span>
        </button>
      `;
    }).join('');

    // 뱃지 클릭 이벤트
    grid.querySelectorAll('.badge-item').forEach(item => {
      item.addEventListener('click', () => {
        const badgeId = item.dataset.badge;
        const badge = BADGES.find(b => b.id === badgeId);
        const isUnlocked = unlocked.some(u => u.id === badgeId);
        showBadgeDetail(badge, isUnlocked);
      });
    });
  }

  function showBadgeDetail(badge, isUnlocked) {
    const messages = {
      streak3: '3일 연속으로 독서를 했어요!',
      streak7: '일주일 동안 매일 책을 읽었어요!',
      streak30: '한 달 동안 하루도 빠짐없이 독서했어요!',
      books10: '총 10권의 책을 읽었어요!',
      books50: '총 50권의 책을 읽었어요!',
      books100: '총 100권의 책을 읽었어요!',
      goal: '이번 달 목표를 달성했어요!',
      weekly: '4주 연속 독서를 했어요!',
    };

    const msg = isUnlocked
      ? `${badge.emoji} ${badge.name}\n\n${messages[badge.id]}`
      : `${badge.emoji} ${badge.name}\n\n아직 획득하지 못한 뱃지예요.\n열심히 독서해서 뱃지를 모아보세요!`;

    showToast(msg);
  }

  // ── 랭킹 렌더링 ──────────────────────────────────────────────
  function renderRanking() { renderPublicLibraries(); }

  // ── 탭 전환 ──────────────────────────────────────────────────
  function wireEvents() {
    document.querySelectorAll('.rank-tab').forEach(tab => {
      tab.addEventListener('click', () => {
        document.querySelectorAll('.rank-tab').forEach(t => t.classList.remove('active'));
        tab.classList.add('active');
        currentTab = tab.dataset.tab;
        renderRanking();
      });
    });

    const settingsBtn = document.getElementById('settingsBtn');
    if (settingsBtn) {
      settingsBtn.addEventListener('click', showProfileEditor);
    }

    const profileGrade = document.getElementById('profileGrade');
    if (profileGrade) {
      profileGrade.addEventListener('click', showProfileEditor);
      profileGrade.style.cursor = 'pointer';
    }
    const profileRegion = document.getElementById('profileRegion');
    if (profileRegion) {
      profileRegion.addEventListener('click', showProfileEditor);
      profileRegion.style.cursor = 'pointer';
    }

    const shareCardBtn = document.getElementById('shareCardBtn');
    if (shareCardBtn) {
      shareCardBtn.addEventListener('click', openShareCard);
    }

    const editGoalBtn = document.getElementById('editGoalBtn');
    if (editGoalBtn) {
      editGoalBtn.addEventListener('click', () => {
        const current = myStats.goalTarget;
        const newGoal = prompt(`이번 달 목표 권수를 입력하세요 (현재: ${current}권)`, current);
        if (newGoal && !isNaN(newGoal) && newGoal > 0) {
          if (window.Storage?.isOwnerCurrent && !Storage.isOwnerCurrent()) { location.reload(); return; }
          localStorage.setItem('monthlyGoal', newGoal);
          myStats.goalTarget = parseInt(newGoal);
          renderGoal();
          showToast(`✅ 목표가 ${newGoal}권으로 변경되었습니다!`);
        }
      });
    }

    const profileAvatar = document.getElementById('profileAvatar');
    if (profileAvatar) {
      // 프로필 편집 — 닉네임·선택 지역·목표
      // + 아바타 변경(카카오 사진 또는 이모지)을 한 화면에서 설정
      profileAvatar.addEventListener('click', showProfileEditor);
      profileAvatar.style.cursor = 'pointer';
    }

    const profileName = document.getElementById('profileName');
    if (profileName) {
      profileName.addEventListener('click', showProfileEditor);
      profileName.style.cursor = 'pointer';
      profileName.style.textDecoration = 'underline';
      profileName.style.textDecorationStyle = 'dotted';
      profileName.style.textDecorationColor = 'rgba(255, 184, 198, 0.5)';
    }

    const notificationBtn = document.getElementById('notificationBtn');
    if (notificationBtn) {
      notificationBtn.addEventListener('click', showNotificationCenter);
    }
  }

  // ── 알림 센터 표시 ────────────────────────────────────────────
  function showNotificationCenter() {
    const modal = document.createElement('div');
    modal.className = 'notification-center';

    const content = notifications.length === 0
      ? `<div class="notification-empty">
           <div class="notification-empty-icon">🔔</div>
           <p>아직 알림이 없어요</p>
         </div>`
      : notifications.map(n => `
          <div class="notification-item ${n.unread ? 'unread' : ''}" data-id="${n.id}">
            <div class="notification-icon">${n.icon}</div>
            <div class="notification-body">
              <div class="notification-text">${escapeHtml(n.text)}</div>
              <div class="notification-time">${escapeHtml(n.time)}</div>
            </div>
          </div>
        `).join('');

    modal.innerHTML = `
      <div class="notification-header">
        <div class="notification-title">
          🔔 알림
        </div>
        <button class="notification-close">✕</button>
      </div>
      <div class="notification-content">
        ${content}
      </div>
    `;

    document.body.appendChild(modal);

    modal.querySelector('.notification-close').addEventListener('click', () => {
      modal.remove();
    });

    modal.querySelectorAll('.notification-item').forEach(item => {
      item.addEventListener('click', () => {
        item.classList.remove('unread');
        const id = item.dataset.id;
        const noti = notifications.find(n => n.id === id);
        if (noti) noti.unread = false;

        // 배지 업데이트
        const unreadCount = notifications.filter(n => n.unread).length;
        const badge = document.getElementById('notificationBadge');
        if (badge) {
          if (unreadCount > 0) {
            badge.textContent = unreadCount;
          } else {
            badge.style.display = 'none';
          }
        }
      });
    });
  }

  // ── 아바타 선택기 ────────────────────────────────────────────
  function showAvatarPicker(onChange) {
    const avatars = [
      '👩', '👨', '👧', '👦', '🧑', '👶', '👵', '👴',
      '👩‍🎓', '👨‍🎓', '👩‍🏫', '👨‍🏫', '🧑‍🚀', '🦸', '🦸‍♀️', '🧙',
      '🐰', '🐻', '🐱', '🐶', '🦊', '🐼', '🦁', '🐯',
      '🐨', '🐷', '🐹', '🐭', '🐮', '🐸', '🐵', '🐧',
      '🦄', '🐲', '🦖', '🐙', '🦋', '🐝', '🐞', '🦉'
    ];

    const modal = document.createElement('div');
    modal.className = 'friend-modal';
    modal.innerHTML = `
      <div class="friend-modal-content">
        <div class="avatar-picker-header">
          <span class="avatar-picker-icon">😊</span>
          <span class="avatar-picker-title">프로필 아바타 선택</span>
        </div>
        <div class="avatar-picker-grid">
          ${avatars.map(emoji => `
            <button class="avatar-picker-btn">${emoji}</button>
          `).join('')}
        </div>
        <button class="cheer-cancel">취소</button>
      </div>
    `;

    document.body.appendChild(modal);

    modal.querySelector('.cheer-cancel').addEventListener('click', () => {
      modal.remove();
    });

    modal.querySelectorAll('.avatar-picker-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const emoji = btn.textContent;
        if (window.Storage?.isOwnerCurrent && !Storage.isOwnerCurrent()) { location.reload(); return; }
        localStorage.setItem('profileAvatar', emoji);
        const mainAvatar = document.getElementById('profileAvatar');
        if (mainAvatar) {
          if (window.setAvatarEl) window.setAvatarEl(mainAvatar, emoji);
          else mainAvatar.textContent = emoji;
        }
        if (typeof onChange === 'function') onChange(emoji);
        showToast(`✅ 프로필 아바타가 변경되었어요!`);
        modal.remove();
      });
    });

    modal.addEventListener('click', (e) => {
      if (e.target === modal) modal.remove();
    });
  }

  // ── Utils ────────────────────────────────────────────────────
  function escapeHtml(s) {
    const d = document.createElement('div');
    d.textContent = String(s ?? '');
    return d.innerHTML;
  }

  function showToast(msg) {
    const toast = document.getElementById('toast');
    if (!toast) return;
    toast.textContent = msg;
    toast.classList.add('show');
    clearTimeout(showToast._t);
    showToast._t = setTimeout(() => toast.classList.remove('show'), 2200);
  }

  // Invalidate private previews/forms even if an account switches away and back.
  let profileOwnerGeneration = 0;
  let profileOwnerId = window.Storage?.getOwner?.() ?? null;
  const profileOwnerClosers = new Set();
  function captureProfileOwner() {
    return { id: window.Storage?.getOwner?.() ?? null, generation: profileOwnerGeneration };
  }
  function isProfileOwnerCurrent(owner) {
    return owner.generation === profileOwnerGeneration && owner.id === profileOwnerId && owner.id === (window.Storage?.getOwner?.() ?? null)
      && (!window.Storage?.isOwnerCurrent || window.Storage.isOwnerCurrent());
  }
  function checkProfileOwner(nextId = window.Storage?.getOwner?.() ?? null) {
    if (nextId === profileOwnerId && (!window.Storage?.isOwnerCurrent || window.Storage.isOwnerCurrent())) return;
    profileOwnerId = nextId;
    profileOwnerGeneration++;
    [...profileOwnerClosers].forEach(close => close());
  }
  if (window.addEventListener) {
    ['storage', 'focus', 'sync-status'].forEach(event => window.addEventListener(event, () => checkProfileOwner()));
  }
  if (window.SB?.enabled && window.SB.onAuthChange) window.SB.onAuthChange((event, session) => {
    if (['SIGNED_IN', 'SIGNED_OUT', 'INITIAL_SESSION'].includes(event)) checkProfileOwner(session?.user?.id ?? null);
  });

  // ── 프로필 편집 모달 ──────────────────────────────────────────
  function showProfileEditor() {
    const owner = captureProfileOwner();
    if (!isProfileOwnerCurrent(owner)) return;
    const ownerId = owner.id;
    const modal = document.createElement('div'); modal.className = 'friend-modal';
    const regions = window.REGIONS || {};
    const city = localStorage.getItem('profileCity') || '';
    const district = localStorage.getItem('profileDistrict') || '';
    const currentAvatar = localStorage.getItem('profileAvatar') || '👩';
    let selectedAvatar = currentAvatar;
    const avatarOptions = [...new Set([currentAvatar, '👩', '👨', '📖', '🌷', '🌿', '🐰', '🐻', '🐱', '🦊', '🐼', '🦉'])];
    modal.innerHTML = `<form class="friend-modal-content" role="dialog" aria-modal="true" aria-labelledby="profileEditorTitle" style="display:flex;flex-direction:column;gap:14px"><h2 id="profileEditorTitle">프로필 편집</h2><fieldset style="border:0;padding:0;margin:0"><legend style="margin-bottom:8px">프로필 그림</legend><div style="display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:6px">${avatarOptions.map((value,index)=>`<button type="button" data-profile-avatar="${index}" aria-label="${index===0 ? '현재 프로필 그림' : value+' 아바타'}" aria-pressed="${value===selectedAvatar}" style="height:44px;min-height:44px;padding:2px;overflow:hidden;border:1px solid #d4a4b5;border-radius:12px;background:var(--bg-paper,#fff);font-size:24px;cursor:pointer"></button>`).join('')}</div></fieldset><label>닉네임<input name="nickname" maxlength="20" value="${escapeAttr(localStorage.getItem('profileName') || '책읽는엄마')}" style="width:100%"></label><p>아이 이름·생년월일·학교·반·상세 주소를 입력하지 마세요.</p><label>시·도 (선택)<select name="city" style="width:100%"><option value="">선택 안 함</option>${Object.keys(regions).map(c => `<option${c === city ? ' selected' : ''}>${escapeHtml(c)}</option>`).join('')}</select></label><label>시·군·구 (선택)<select name="district" style="width:100%"></select></label><label>이번 달 목표 (권)<input type="number" name="goal" min="1" max="200" value="${myStats.goalTarget || 20}"></label><a href="settings.html">내 서재 공개 설정</a><div style="display:flex;gap:10px"><button type="button" id="profileCancel">취소</button><button type="submit">저장</button></div></form>`;
    document.body.appendChild(modal);
    let closed = false;
    const previousFocus = document.activeElement;
    const close = () => {
      if (closed) return;
      closed = true;
      profileOwnerClosers.delete(close);
      document.removeEventListener('keydown',onKeydown);
      modal.remove();
      previousFocus?.focus();
    };
    const onKeydown = event => {
      if (event.key === 'Escape') { event.preventDefault(); close(); }
      if (event.key === 'Tab') {
        const controls = [...modal.querySelectorAll('input, select, a, button:not(:disabled)')];
        const first = controls[0], last = controls[controls.length-1];
        if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
      }
    };
    document.addEventListener('keydown',onKeydown);
    profileOwnerClosers.add(close);
    const avatarButtons = [...modal.querySelectorAll('[data-profile-avatar]')];
    avatarButtons.forEach((button,index) => {
      const value = avatarOptions[index];
      if (window.setAvatarEl) window.setAvatarEl(button,/^data:image\//i.test(value) ? '📖' : value);
      else button.textContent = /^(https?:|data:image\/)/i.test(value) ? '📖' : value;
      if (value === selectedAvatar) button.style.outline = '2px solid #a55f7a';
      button.addEventListener('click', () => {
        if (!isProfileOwnerCurrent(owner)) { close(); return; }
        selectedAvatar = value;
        avatarButtons.forEach((choice,i) => {
          const selected = avatarOptions[i] === selectedAvatar;
          choice.setAttribute('aria-pressed',String(selected));
          choice.style.outline = selected ? '2px solid #a55f7a' : '';
        });
      });
    });
    const form = modal.querySelector('form');
    function updateDistrict() {
      form.elements.district.innerHTML = '<option value="">선택 안 함</option>' + (regions[form.elements.city.value] || []).map(d => `<option${d === district ? ' selected' : ''}>${escapeHtml(d)}</option>`).join('');
    }
    updateDistrict(); form.elements.city.addEventListener('change', updateDistrict);
    form.elements.nickname.focus();
    modal.querySelector('#profileCancel').addEventListener('click', close);
    modal.addEventListener('click', e => { if (e.target === modal) close(); });
    form.addEventListener('submit', async e => {
      e.preventDefault();
      if (closed || !isProfileOwnerCurrent(owner)) { close(); return; }
      const profile = {avatar:selectedAvatar,public_nickname:form.elements.nickname.value.trim() || '책읽는엄마',nickname:form.elements.nickname.value.trim() || '책읽는엄마',city:form.elements.city.value || null,district:form.elements.district.value || null,monthly_goal:Math.min(200,Math.max(1,Number(form.elements.goal.value) || 20))};
      const saveButton = form.querySelector('button[type="submit"]');
      saveButton.disabled = true;
      try {
        if (!isProfileOwnerCurrent(owner)) throw new Error('account');
        if (ownerId) {
          const user = await window.SB.getUser();
          if (!user || user.id !== ownerId || !isProfileOwnerCurrent(owner)) throw new Error('account');
          const saved = await window.SB.upsertProfile(profile, {expectedUserId:ownerId});
          if (!saved || saved.id !== ownerId || !window.Storage.isOwnerCurrent() || window.Storage.getOwner() !== ownerId) throw new Error('save');
        } else if (window.Storage && window.Storage.getOwner() !== null) throw new Error('account');
        if (closed || !isProfileOwnerCurrent(owner)) throw new Error('account');
        window.Sync.writeLocalProfile(profile); loadProfile(); myStats.goalTarget = profile.monthly_goal; renderGoal(); close();
        showToast(ownerId ? '프로필을 저장했어요' : '이 기기에 프로필을 저장했어요');
      } catch (_) {
        if (closed || !isProfileOwnerCurrent(owner)) { close(); return; }
        showToast('프로필 저장을 확인하지 못했어요. 계정을 확인한 뒤 다시 저장해 주세요.');
        saveButton.disabled = false;
        return;
      }
      renderPublicLibraries();
    });
  }

  // ── 공유 카드 (Canvas 1080×1350) ──────────────────────────────
  async function openShareCard() {
    const button = document.getElementById('shareCardBtn');
    if (button?.disabled) return;
    if (button) button.disabled = true;
    try {
      await showShareCard();
    } catch (_) {
      showToast('카드를 만들지 못했어요. 잠시 후 다시 눌러 주세요.');
    } finally {
      if (button) button.disabled = false;
    }
  }

  async function showShareCard(options = {}, previewOnly = false) {
    const owner = captureProfileOwner();
    if (!isProfileOwnerCurrent(owner)) throw new Error('account');
    if (typeof options === 'string') options = { theme: options, layout: 'monthly' };
    const layout = ['profile', 'monthly', 'garden', 'collage', 'milestone'].includes(options.layout) ? options.layout : 'profile';
    const themes = { paper: 'monthly-paper.png', coffee: 'reading-coffee.png', forest: 'reading-forest.png', bookshelf: 'profile-bookshelf.png', garden: 'garden-postcard.png' };
    const theme = Object.hasOwn(themes, options.theme) ? options.theme : layout === 'garden' ? 'garden' : layout === 'profile' ? 'bookshelf' : 'paper';
    const name = localStorage.getItem('profileName') || '책읽는엄마';
    const avatar = localStorage.getItem('profileAvatar') || '👩';
    const books = window.Storage ? Storage.getAllBooks() : [];
    const completed = books.filter(book => !book.status);
    const now = new Date();
    const today = `${now.getFullYear()}-${String(now.getMonth()+1).padStart(2,'0')}-${String(now.getDate()).padStart(2,'0')}`;
    const month = today.slice(0,7);
    const monthBooks = completed.filter(book => book.readDate && book.readDate.slice(0,7) === month && book.readDate <= today);
    const featured = (layout === 'monthly' ? monthBooks : books).slice().sort((a,b) => String(b.readDate || b.createdAt || '').localeCompare(String(a.readDate || a.createdAt || ''))).slice(0,layout === 'collage' ? 6 : 3);
    const garden = window.ReadingGarden ? ReadingGarden.getGarden(books) : null;
    const decorations = layout === 'garden' ? window.ReadingGarden?.getCollection?.(books).equipped || [] : [];
    await document.fonts?.ready;
    const [avatarImage, brandImage, paperImage, growthImage, matureImage, ...covers] = await Promise.all([
      /^(https?:|data:image\/)/i.test(avatar) ? _loadCardImage(avatar) : null,
      _loadCardImage('img/3YzCR.png'),
      _loadCardImage('img/cards/' + themes[theme]),
      layout === 'garden' ? _loadCardImage('img/garden/growth-sprites.png') : null,
      layout === 'garden' ? _loadCardImage('img/garden/mature-trees.png') : null,
      ...featured.map(book => /^https?:\/\//i.test(book.thumbnail || '') ? _loadCardImage('https://book-tracker-aladin.obangti.workers.dev/image-proxy?url=' + encodeURIComponent(book.thumbnail.replace(/^http:/i,'https:'))) : null),
    ]);
    const decorationImages=await Promise.all(decorations.map(item=>_loadCardImage('data:image/svg+xml;charset=utf-8,'+encodeURIComponent(item.svg))));
    const W = 1080, H = 1350;
    const canvas = document.createElement('canvas');
    canvas.width = W; canvas.height = H;
    const ctx = canvas.getContext('2d');
    if (!ctx) throw new Error('이미지를 만들지 못했어요');
    if (paperImage) ctx.drawImage(paperImage, 0, 0, W, H);
    else { const bg = ctx.createLinearGradient(0,0,0,H); bg.addColorStop(0,'#FFF8F0'); bg.addColorStop(1,'#FBE8F1');ctx.fillStyle=bg;ctx.fillRect(0,0,W,H); }
    const text = (value,x,y,size=30,color='#705460',weight=500) => {
      ctx.fillStyle=color;
      let fitted=size;
      ctx.font=`${weight} ${fitted}px "Gowun Batang", serif`;
      while(fitted>20 && ctx.measureText(String(value)).width>880) ctx.font=`${weight} ${--fitted}px "Gowun Batang", serif`;
      let label=String(value);
      while(label.length>1 && ctx.measureText(label).width>880) label=label.slice(0,-2)+'…';
      ctx.fillText(label,x,y);
    };
    ctx.textAlign='center';
    if (brandImage) ctx.drawImage(brandImage, W/2-43,44,86,86);
    text('맘스북스',W/2,175,48,'#A85F78',700);
    const drawAvatar = (y,r=56) => {
      ctx.fillStyle='#fff';ctx.beginPath();ctx.arc(W/2,y,r+6,0,Math.PI*2);ctx.fill();
      if (avatarImage) {
        ctx.save();ctx.beginPath();ctx.arc(W/2,y,r,0,Math.PI*2);ctx.clip();
        const side=Math.min(avatarImage.naturalWidth,avatarImage.naturalHeight);
        ctx.drawImage(avatarImage,(avatarImage.naturalWidth-side)/2,(avatarImage.naturalHeight-side)/2,side,side,W/2-r,y-r,r*2,r*2);ctx.restore();
      } else {
        const emoji=/^(?:\p{Extended_Pictographic}|\p{Emoji_Presentation}|[\u200d\ufe0f\u20e3]|\p{Emoji_Modifier}){1,16}$/u.test(avatar) ? avatar : '📖';
        ctx.textBaseline='middle';ctx.font=`${r}px sans-serif`;ctx.fillStyle='#705460';ctx.fillText(emoji,W/2,y);ctx.textBaseline='alphabetic';
      }
    };
    const drawBooks = (y, compact = false) => {
      if (!featured.length) return;
      const width=compact?132:194,height=compact?176:264,gap=42,start=(W-featured.length*width-(featured.length-1)*gap)/2;
      featured.forEach((book,i) => {
        const x=start+i*(width+gap);
        ctx.fillStyle='rgba(255,255,255,.86)';_roundRect(ctx,x-10,y-10,width+20,height+70,12);ctx.fill();
        const cover=covers[i];
        if (cover) {const ratio=Math.min(width/cover.naturalWidth,height/cover.naturalHeight);const cw=cover.naturalWidth*ratio,ch=cover.naturalHeight*ratio;ctx.drawImage(cover,x+(width-cw)/2,y+(height-ch)/2,cw,ch);}
        else {ctx.fillStyle='#F5DDE6';ctx.fillRect(x,y,width,height);text('책',x+width/2,y+height/2,50,'#AD667B',700);}
        ctx.font='600 22px "Gowun Batang", serif';ctx.fillStyle='#705460';
        let title=String(book.title||'제목 없음');while(title.length>1&&ctx.measureText(title).width>width) title=title.slice(0,-1);
        if(title!==book.title) title=title.slice(0,-1)+'…';ctx.fillText(title,x+width/2,y+height+36,width);
      });
    };
    if (layout === 'profile') {
      const compact = theme === 'bookshelf';
      drawAvatar(compact?260:294,compact?48:64);
      text(name,W/2,compact?355:416,44,'#5F4652',700);
      text('우리 집 작은 책장',W/2,compact?407:480,28);
      text(books.length ? `서재에 담은 ${books.length}권` : '첫 이야기를 기다리는 책장',W/2,compact?467:568,compact?32:38,'#A85F78',700);
      if (featured.length) {
        drawBooks(compact?505:650,compact);
        ctx.fillStyle='rgba(255,250,246,.92)';_roundRect(ctx,330,compact?735:1027,420,56,12);ctx.fill();
        text(`함께 읽은 책 ${completed.length}권`,W/2,compact?772:1065,compact?25:28);
      } else {
        text('좋아하는 책을 만나고',W/2,compact?565:744,34);
        text('우리만의 기록을 남겨요',W/2,compact?625:804,34);
      }
    } else if (layout === 'collage') {
      text(name,W/2,278,40,'#5F4652',700);
      text('나의 취향 책장',W/2,345,48,'#A85F78',700);
      text(books.length ? `서재에 모인 ${books.length}권 · 내 서재에서 고른 책` : '좋아하는 책으로 채워 갈 공간',W/2,400,26);
      featured.forEach((book,i) => {
        const x=235+(i%3)*220,y=460+Math.floor(i/3)*320,width=170,height=235;
        ctx.fillStyle='rgba(255,250,246,.94)';_roundRect(ctx,x-14,y-14,width+28,height+72,12);ctx.fill();
        const cover=covers[i];
        if(cover){const ratio=Math.min(width/cover.naturalWidth,height/cover.naturalHeight),cw=cover.naturalWidth*ratio,ch=cover.naturalHeight*ratio;ctx.drawImage(cover,x+(width-cw)/2,y+(height-ch)/2,cw,ch);}
        else {ctx.fillStyle='#F5DDE6';ctx.fillRect(x,y,width,height);text('책',x+width/2,y+140,42);}
        ctx.font='600 22px "Gowun Batang", serif';ctx.fillStyle='#705460';
        let title=String(book.title||'제목 없음');
        while(title.length>1&&ctx.measureText(title).width>width)title=title.slice(0,-2)+'…';
        ctx.fillText(title,x+width/2,y+height+36,width);
      });
      if(!featured.length){text('아직 비어 있는 책장',W/2,660,46,'#A85F78',700);text('첫 책을 담으면 표지가 모여요',W/2,740,30);}
    } else if (layout === 'milestone') {
      drawAvatar(285,56);
      text(name,W/2,400,38,'#5F4652',700);
      text('한 권씩, 여기까지',W/2,475,44,'#A85F78',700);
      text(`${completed.length}권`,W/2,655,132,'#A85F78',700);
      text('지금까지 함께 읽은 책',W/2,720,30);
      const milestones=[1,10,20,50,100,200,500,1000];
      const reached=milestones.filter(count=>count<=completed.length).pop();
      const next=milestones.find(count=>count>completed.length);
      ctx.fillStyle='rgba(255,250,246,.97)';_roundRect(ctx,200,775,680,260,20);ctx.fill();
      text(reached ? `${reached}권의 발자국을 남겼어요` : '첫 완독의 순간을 기다려요',W/2,840,34,'#5F4652',700);
      if(next){
        ctx.fillStyle='#EDD8E0';_roundRect(ctx,250,900,580,20,10);ctx.fill();
        if(completed.length){ctx.fillStyle='#BD7E94';_roundRect(ctx,250,900,Math.max(20,580*completed.length/next),20,10);ctx.fill();}
        text(`다음 발자국 ${next}권까지 ${next-completed.length}권`,W/2,975,27);
      } else text('쌓인 이야기만큼 깊어지는 우리 책장',W/2,945,27);
    } else if (layout === 'monthly') {
      const compact = theme === 'bookshelf';
      text(`${now.getFullYear()}년 ${now.getMonth()+1}월`,W/2,compact?266:300,30);
      text('이번 달, 함께 읽은 책',W/2,compact?329:370,42,'#5F4652',700);
      if (monthBooks.length) {
        text(`${monthBooks.length}권`,W/2,compact?470:535,108,'#B8708B',700);
        text(`${name}의 책갈피`,W/2,compact?520:594,26);
        drawBooks(compact?555:660,compact);
        ctx.fillStyle='rgba(255,250,246,.92)';_roundRect(ctx,290,compact?790:1022,500,56,12);ctx.fill();
        text(monthBooks.length>3 ? '최근에 읽은 세 권을 담았어요' : '책을 덮어도 이야기는 남아요',W/2,compact?828:1060,27);
      } else {
        text('아직 빈 책갈피',W/2,560,54,'#B8708B',700);
        text('이번 달 첫 책을 만나면',W/2,680,32);
        text('여기에 이야기가 쌓여요',W/2,740,32);
        text(name,W/2,965,30);
      }
    } else {
      text(`${name}의`,W/2,290,30);
      text('책으로 자라는 정원',W/2,362,48,'#5F4652',700);
      if (garden) {
        const trees=[...garden.matureTrees,...(garden.currentTree?[garden.currentTree]:[])];
        const visible=trees.slice(-3),size=240,start=(W-visible.length*size)/2;
        visible.forEach((tree,i) => {
          const mature=tree.stage===5,image=mature?matureImage:growthImage;
          if(!image)return;
          const sw=image.naturalWidth/3,sh=mature?image.naturalHeight:image.naturalHeight/2;
          const col=mature?['forest','flower','fruit'].indexOf(tree.seed):tree.stage%3,row=mature?0:Math.floor(tree.stage/3);
          const trim=!mature&&tree.stage<3?.94:1;
          ctx.drawImage(image,col*sw,row*sh,sw,sh*trim,start+i*size,490,size,size*trim);
        });
        if(!trees.length) {text('첫 씨앗을 기다려요',W/2,620,46,'#A85F78',700);text('서재에서 마음에 드는 씨앗을 골라 주세요',W/2,690,26);}
        if(theme==='bookshelf'){ctx.fillStyle='rgba(255,250,246,.94)';_roundRect(ctx,270,766,540,246,20);ctx.fill();}
        text(`함께 읽은 책 ${garden.count}권`,W/2,820,38,'#A85F78',700);
        text(garden.matureTrees.length ? `다 자란 나무 ${garden.matureTrees.length}그루` : '한 권씩 읽으며 천천히 자라요',W/2,885,29);
        if(garden.currentTree)text(`지금 자라는 나무 · ${garden.currentCount}/20권`,W/2,945,26);
        if(trees.length>3)text('최근 나무 세 그루',W/2,1000,22);
        if(decorations.length){
          const width=decorations.length*160+48;
          ctx.fillStyle='rgba(255,250,246,.94)';_roundRect(ctx,(W-width)/2,1012,width,138,16);ctx.fill();
        }
        decorations.forEach((item,i) => {
          const x=W/2+(i-(decorations.length-1)/2)*160;
          if(decorationImages[i])ctx.drawImage(decorationImages[i],x-36,1025,72,72);
          text(item.name,x,1130,22);
        });
      } else text('서재에서 나의 정원을 만나 보세요',W/2,650,32);
    }
    ctx.fillStyle='rgba(255,250,246,.9)';_roundRect(ctx,310,H-146,460,112,20);ctx.fill();
    text('맘스북스',W/2,H-104,38,'#A85F78',700);
    text('아이와 함께한 독서 기록',W/2,H-59,23);
    const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/png',.95));
    if(!blob){if(previewOnly)throw new Error('이미지를 만들지 못했어요');showToast('이미지 생성 실패');return;}
    if (!isProfileOwnerCurrent(owner)) throw new Error('account');
    if(previewOnly)return blob;
    _showShareCardModal(URL.createObjectURL(blob),blob,name,next=>showShareCard(next,true),{layout,theme},owner);
  }

  function _loadCardImage(source) {
    return new Promise(resolve => {
      const image = new Image();
      const finish = value => {
        clearTimeout(timer);
        image.onload = image.onerror = null;
        resolve(value);
      };
      const timer = setTimeout(() => finish(null), 3500);
      image.crossOrigin = 'anonymous';
      image.onload = () => finish(image.naturalWidth && image.naturalHeight ? image : null);
      image.onerror = () => finish(null);
      image.src = source.replace(/^http:\/\//i, 'https://');
    });
  }

  function _roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.lineTo(x + w - r, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + r);
    ctx.lineTo(x + w, y + h - r);
    ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    ctx.lineTo(x + r, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - r);
    ctx.lineTo(x, y + r);
    ctx.quadraticCurveTo(x, y, x + r, y);
    ctx.closePath();
  }

  function _showShareCardModal(imgUrl, blob, name, renderTheme, initial = {layout: 'profile', theme: 'bookshelf'}, owner = captureProfileOwner()) {
    const previousFocus = document.activeElement === document.body ? document.getElementById('shareCardBtn') : document.activeElement;
    const modal = document.createElement('div');
    modal.className = 'friend-modal';
    modal.innerHTML = `
      <div class="friend-modal-content" role="dialog" aria-modal="true" aria-labelledby="shareCardTitle" style="max-width:380px;padding:20px;max-height:90dvh;overflow:auto">
        <div style="text-align:center;margin-bottom:14px">
          <div id="shareCardTitle" style="font-size:16px;font-weight:700;color:var(--text-dark);margin-bottom:6px">독서 기록 나누기</div>
          <div style="font-size:12px;color:var(--text-gray)">소중한 독서의 순간을 이미지로 간직해요</div>
        </div>
        <div aria-label="카드 종류" style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin-bottom:14px">
          <button type="button" data-card-layout="profile" class="share-card-choice">우리 집 책장</button>
          <button type="button" data-card-layout="monthly" class="share-card-choice">이번 달 기록</button>
          <button type="button" data-card-layout="garden" class="share-card-choice">독서 정원</button>
          <button type="button" data-card-layout="collage" class="share-card-choice">표지 모아보기</button>
          <button type="button" data-card-layout="milestone" class="share-card-choice">독서 발자국</button>
        </div>
        <p style="font-size:13px;margin:0 0 8px;color:var(--text-dark)">그림을 골라 보세요</p>
        <div aria-label="카드 그림" style="display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px;margin-bottom:14px">
          ${[['bookshelf','profile-bookshelf','책장'],['paper','monthly-paper','편지'],['coffee','reading-coffee','커피'],['forest','reading-forest','동물'],['garden','garden-postcard','정원']].map(([id,file,label])=>`<button type="button" data-card-theme="${id}" class="share-card-choice" style="padding:3px;font-size:11px"><img src="img/cards/thumbs/${file}.webp" alt="" width="64" height="54" loading="lazy" decoding="async" style="display:block;width:100%;height:54px;object-fit:cover;border-radius:7px;margin-bottom:4px">${label}</button>`).join('')}
        </div>
        <style>.share-card-choice{min-width:0;min-height:44px;border:1px solid #ecd1da;border-radius:10px;background:#fff8fa;color:#80596a;font:inherit;font-size:12px;padding:9px 3px;cursor:pointer}.share-card-choice[aria-pressed="true"]{background:#fbe0e9;border-color:#c57792;box-shadow:0 0 0 1px #c57792}.share-card-choice:focus-visible{outline:2px solid #a55f7a;outline-offset:2px}</style>
        <p id="shareCardStatus" role="status" style="font-size:12px;color:var(--text-gray);margin:0 0 8px"></p>
        <div style="background:#f5f5f5;border-radius:12px;overflow:hidden;margin-bottom:14px">
          <img id="shareCardPreview" src="${imgUrl}" alt="독서 기록 카드 미리보기" style="width:100%;display:block">
        </div>
        <div style="display:flex;gap:8px">
          <button id="shareCardCancel" class="cheer-cancel" style="flex:1;margin:0;padding:14px 6px;font-size:13px;white-space:nowrap">닫기</button>
          <button id="shareCardDownload" class="encouragement-btn" style="flex:1;margin:0;padding:14px 6px;font-size:13px;white-space:nowrap">저장하기</button>
          <button id="shareCardShare" class="encouragement-btn" style="flex:1;margin:0;padding:14px 6px;font-size:13px;white-space:nowrap">공유하기</button>
        </div>
      </div>
    `;
    document.body.appendChild(modal);

    let closed = false, revision = 0;
    const close = () => {
      if (closed) return;
      closed = true;
      profileOwnerClosers.delete(close);
      revision++;
      document.removeEventListener('keydown', onKeydown);
      URL.revokeObjectURL(imgUrl); modal.remove();
      previousFocus?.focus();
    };
    profileOwnerClosers.add(close);
    const ensureOwner = () => {
      if (!closed && isProfileOwnerCurrent(owner)) return true;
      close();
      return false;
    };
    const onKeydown = e => {
      if (e.key === 'Escape') close();
      if (e.key === 'Tab') {
        const buttons = [...modal.querySelectorAll('select, button:not(:disabled)')];
        const first = buttons[0], last = buttons[buttons.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    };
    if (!ensureOwner()) return;
    document.addEventListener('keydown', onKeydown);
    modal.querySelector('[data-card-layout]').focus();
    modal.addEventListener('click', e => { if (e.target === modal) close(); });
    modal.querySelector('#shareCardCancel').addEventListener('click', close);

    let selected = {...initial};
    const updateChoices = () => modal.querySelectorAll('[data-card-layout],[data-card-theme]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.cardLayout ? button.dataset.cardLayout === selected.layout : button.dataset.cardTheme === selected.theme)));
    updateChoices();
    const downloadButton = modal.querySelector('#shareCardDownload');
    const shareButton = modal.querySelector('#shareCardShare');
    const status = modal.querySelector('#shareCardStatus');
    let applied = {...initial};
    let rendering = false;
    const regenerate = async () => {
      if (!ensureOwner()) return;
      const request = ++revision;
      const next = {...selected};
      rendering = true;
      downloadButton.disabled = shareButton.disabled = true;
      status.textContent = '카드를 만들고 있어요…';
      let nextUrl;
      try {
        const nextBlob = await renderTheme(next);
        if (!ensureOwner() || request !== revision) return;
        nextUrl = URL.createObjectURL(nextBlob);
        const preview = new Image();
        preview.src = nextUrl;
        await preview.decode();
        if (!ensureOwner() || request !== revision) { URL.revokeObjectURL(nextUrl); return; }
        const oldUrl = imgUrl;
        imgUrl = nextUrl;
        blob = nextBlob;
        modal.querySelector('#shareCardPreview').src = imgUrl;
        URL.revokeObjectURL(oldUrl);
        applied = next;
        status.textContent = '새 카드가 준비됐어요';
      } catch (_) {
        if (nextUrl) URL.revokeObjectURL(nextUrl);
        if (!closed && request === revision) {
          selected = {...applied};
          updateChoices();
          status.textContent = '카드를 만들지 못했어요. 다시 골라 주세요.';
        }
      } finally {
        if (!closed && request === revision) {
          rendering = false;
          downloadButton.disabled = shareButton.disabled = sharing;
        }
      }
    };
    modal.querySelectorAll('[data-card-layout],[data-card-theme]').forEach(button => button.addEventListener('click', () => {
      if(button.dataset.cardLayout) selected.layout = button.dataset.cardLayout;
      else selected.theme = button.dataset.cardTheme;
      updateChoices();
      regenerate();
    }));

    modal.querySelector('#shareCardDownload').addEventListener('click', async () => {
      if (!ensureOwner() || sharing || rendering) return;
      if (window.NativeBridge?.isNative) {
        if (sharing) return;
        sharing = true;
        downloadButton.disabled = shareButton.disabled = true;
        try {
          const result = await window.NativeBridge.shareImage(blob, { title: '맘스북스 독서 기록' });
          if (ensureOwner() && !result.cancelled) showToast('선택한 앱에서 저장을 완료해 주세요.');
        } catch (_) { showToast('이미지를 저장하지 못했어요. 다시 시도해 주세요.'); }
        finally {
          sharing = false;
          if (!closed && !rendering) downloadButton.disabled = shareButton.disabled = false;
        }
        return;
      }
      const a = document.createElement('a');
      a.href = imgUrl;
      a.download = `momsbooks_${applied.layout}_${new Date().toISOString().slice(0,10)}.png`;
      document.body.appendChild(a); a.click(); a.remove();
      showToast('이미지 저장을 시작했어요.');
    });

    let sharing = false;
    modal.querySelector('#shareCardShare').addEventListener('click', async () => {
      if (!ensureOwner() || sharing || rendering) return;
      sharing = true;
      downloadButton.disabled = shareButton.disabled = true;
      try {
        if (window.NativeBridge?.isNative) {
          const result = await window.NativeBridge.shareImage(blob, { title: '맘스북스 독서 기록', text: `${name}의 독서 기록 · 맘스북스` });
          if (ensureOwner() && result.success) close();
          return;
        }
        const file = new File([blob], 'momsbooks_share.png', { type: 'image/png' });
        if (navigator.share && navigator.canShare?.({ files: [file] })) {
          await navigator.share({
            files: [file],
            title: '맘스북스 독서 기록',
            text: `${name}의 독서 기록 · 맘스북스`,
          });
          close();
        } else {
          showToast('이 기기는 공유 미지원 — 저장 후 직접 공유해주세요');
        }
      } catch (e) {
        if (e.name !== 'AbortError') showToast('공유하지 못했어요. 이미지 저장을 이용해 주세요.');
      } finally {
        sharing = false;
        if (!closed && !rendering) downloadButton.disabled = shareButton.disabled = false;
      }
    });
  }

  function escapeAttr(s) { return String(s ?? '').replace(/"/g, '&quot;'); }
})();
