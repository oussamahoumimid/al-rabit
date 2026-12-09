// All Arabic UI text lives here, so wording can be changed in one place.

export const t = {
  appName: "الرابط العجيب",
  tagline: "اكذب بإتقان... واكشف الحقيقة!",

  home: {
    nameLabel: "اسمك في اللعبة",
    namePlaceholder: "مثلاً: أبو العريف",
    createRoom: "أنشئ غرفة جديدة",
    or: "أو",
    codeLabel: "كود الغرفة",
    codePlaceholder: "••••",
    joinRoom: "ادخل الغرفة",
  },

  lobby: {
    roomCode: "كود الغرفة",
    invite: "ادعُ أصدقاءك",
    copied: "تم نسخ رابط الدعوة ✓",
    inviteText: (code) => `تعال العب معي «الرابط العجيب»! كود الغرفة: ${code}`,
    players: (n, max) => `اللاعبون (${n}/${max})`,
    host: "المضيف",
    you: "أنت",
    offline: "انقطع...",
    settings: "إعدادات اللعبة",
    rounds: "عدد الجولات",
    roundPerPlayer: "جولة لكل لاعب",
    speed: "السرعة",
    speeds: { fast: "سريع", normal: "عادي", relaxed: "مريح" },
    difficulty: "الصعوبة",
    difficulties: { progressive: "📈 تدريجي", easy: "👶 سهل", hard: "🧠 صعب" },
    start: "ابدأ اللعبة 🚀",
    waitingPlayers: (n, min) => `بانتظار لاعبين (${n}/${min})`,
    waitingHost: "بانتظار المضيف ليبدأ اللعبة...",
    leave: "مغادرة الغرفة",
  },

  round: {
    label: (n, total) => `الجولة ${n} من ${total}`,
    tellerYou: "أنت صاحب الحقيقة 🕵️",
    tellerIs: (name) => `صاحب الحقيقة: ${name}`,
    spectator: "انضممت أثناء الجولة، ستشارك من الجولة القادمة 👀",
    tellerTimeout: "لم يكتب صاحب الحقيقة رابطه في الوقت، فأعدنا الجولة بكلمتين جديدتين 🔄",
    swapped: "بدّل صاحب الحقيقة الكلمتين، اكتب رابطك من جديد 🔄",
    levels: { easy: "🟢 سهل", medium: "🟡 متوسط", hard: "🔴 صعب" },
    waitingFor: "بانتظار:",
  },

  writing: {
    tellerHint: "اكتب رابطاً حقيقياً وذكياً يجمع الكلمتين",
    firstRoundTip: "💡 فكّر في: اللون، الشكل، المكان، الصوت، الطعم، الاستخدام... ما الذي تشترك فيه الكلمتان؟",
    swap: "🔄 تبديل الكلمتين (مرة واحدة)",
    fakerHint: "اكتب رابطاً مزيفاً مقنعاً لتخدع الآخرين 😈",
    placeholder: "مثلاً: كلاهما يعمل بصمت طوال اليوم...",
    send: "أرسل الرابط ✍️",
    sent: "تم الإرسال ✓",
    edit: "تعديل",
    progress: (n, total) => `كتب ${n} من ${total}`,
  },

  voting: {
    question: "أي رابط هو الحقيقي؟ 🤔",
    tellerWatch: "أنت صاحب الحقيقة فلا تصوّت. راقب من سيكتشف رابطك 😏",
    yourLink: "رابطك",
    confirm: "صوّت لهذا الرابط ✅",
    pick: "اختر رابطاً",
    voted: "تم التصويت ✓ بانتظار الباقين...",
    progress: (n, total) => `صوّت ${n} من ${total}`,
  },

  reveal: {
    title: "لحظة الكشف! 🎉",
    trueLink: "✅ الرابط الحقيقي",
    by: (name) => `بقلم ${name}`,
    fooled: (n) => (n === 0 ? "لم يخدع أحداً" : n === 1 ? "خدع لاعباً واحداً 😈" : `خدع ${n} لاعبين 😈`),
    found: (n) => (n === 0 ? "لم يكتشفه أحد 😱" : n === 1 ? "اكتشفه لاعب واحد" : `اكتشفه ${n} لاعبين`),
    roundPoints: "نقاط هذه الجولة",
    scoreboard: "الترتيب",
    next: "الجولة التالية ➡️",
    final: "النتائج النهائية 🏆",
    waitingHost: "بانتظار المضيف ليكمل...",
  },

  final: {
    title: "النتائج النهائية 🏆",
    winner: (names) => `الفائز: ${names}`,
    points: (n) => `${n} نقطة`,
    share: "📤 شارك النتيجة",
    shareText: (lines) => `🏆 نتائج «الرابط العجيب»\n${lines}\n\nالعب معنا:`,
    copied: "تم نسخ النتيجة ✓",
    imageFooter: "العب معنا:",
    playAgain: "العب مرة أخرى 🔁",
    waitingHost: "المضيف يستطيع بدء لعبة جديدة",
  },

  sound: {
    on: "تشغيل الصوت",
    off: "كتم الصوت",
  },

  paused: {
    title: "⏸️ اللعبة متوقفة مؤقتاً",
    waiting: (n, min) => `بانتظار عودة اللاعبين (${n}/${min} متصلين)`,
    timerKept: "الوقت المتبقي محفوظ، وسنكمل فور عودتهم",
    endGame: "إنهاء اللعبة وعرض النتائج",
  },

  connection: {
    offline: "انقطع الاتصال... جاري إعادة المحاولة",
  },

  errors: {
    name_too_short: "الاسم قصير جداً (حرفان على الأقل)",
    name_too_long: "الاسم طويل جداً (15 حرفاً كحد أقصى)",
    name_invalid: "اكتب اسماً فيه حروف",
    name_blocked: "هذا الاسم غير مناسب، اختر اسماً آخر 😇",
    name_taken: "هذا الاسم مستخدم في الغرفة، اختر اسماً آخر",
    room_not_found: "لا توجد غرفة بهذا الكود",
    room_full: "الغرفة ممتلئة",
    game_in_progress: "اللعبة بدأت بالفعل في هذه الغرفة",
    not_host: "هذا الإجراء للمضيف فقط",
    not_enough_players: "نحتاج 3 لاعبين على الأقل",
    session_expired: "انتهت جلستك، ادخل الغرفة من جديد",
    server_busy: "الخادم مشغول، حاول بعد قليل",
    bad_request: "طلب غير صالح",
    timeout: "الخادم لا يستجيب، تحقق من اتصالك",
    wrong_phase: "انتهى وقت هذه المرحلة",
    not_in_round: "ستشارك من الجولة القادمة",
    link_too_short: "الرابط قصير جداً (5 أحرف على الأقل)",
    link_too_long: "الرابط طويل جداً (120 حرفاً كحد أقصى)",
    link_duplicate: "هذا الرابط مطابق لرابط لاعب آخر، اكتب شيئاً مختلفاً",
    cannot_vote: "لا يمكنك التصويت في هذه الجولة",
    already_voted: "لقد صوّتت بالفعل",
    own_link: "لا يمكنك التصويت لرابطك 😄",
    not_teller: "تبديل الكلمتين لصاحب الحقيقة فقط",
    already_swapped: "يمكن تبديل الكلمتين مرة واحدة فقط في كل جولة",
    link_blocked: "جرّب صياغة أخرى 😇",
    link_has_url: "الروابط الإلكترونية والبريد غير مسموحة في اللعبة",
    link_has_number: "أرقام الهواتف غير مسموحة في اللعبة",
    link_not_arabic: "اكتب الرابط بالحروف العربية في الغالب ✍️",
    game_paused: "اللعبة متوقفة مؤقتاً بانتظار اللاعبين",
    slow_down: "على مهلك! 😅 انتظر ثانية ثم حاول مجدداً",
    unknown: "حدث خطأ غير متوقع",
  },
};

export function errorText(code) {
  return t.errors[code] ?? t.errors.unknown;
}
