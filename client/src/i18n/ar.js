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
    start: "ابدأ اللعبة 🚀",
    waitingPlayers: (n, min) => `بانتظار لاعبين (${n}/${min})`,
    waitingHost: "بانتظار المضيف ليبدأ اللعبة...",
    leave: "مغادرة الغرفة",
  },

  playing: {
    title: "بدأت اللعبة! 🎉",
    soon: "الجولات قادمة في المرحلة التالية (M2).",
  },

  connection: {
    offline: "انقطع الاتصال... جاري إعادة المحاولة",
  },

  errors: {
    name_too_short: "الاسم قصير جداً (حرفان على الأقل)",
    name_too_long: "الاسم طويل جداً (15 حرفاً كحد أقصى)",
    name_invalid: "اكتب اسماً فيه حروف",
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
    unknown: "حدث خطأ غير متوقع",
  },
};

export function errorText(code) {
  return t.errors[code] ?? t.errors.unknown;
}
