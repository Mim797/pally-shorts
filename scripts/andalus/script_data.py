# -*- coding: utf-8 -*-
"""محتوى فيلم «قصة الأندلس: صعود، ازدهار، سقوط» — نصّ مشكول كاملاً."""

TITLE = "قِصَّةُ الْأَنْدَلُسِ"
SUBTITLE = "صُعُودٌ، وَازْدِهَارٌ، وَسُقُوطٌ"
HOOK_STAMP = "١٤٩٢"
CREDITS = ("الصُّوَرُ: وِيكِيمِيدِيَا كُومِنْز\n"
           "الْأَبْيَاتُ: لِسَانُ الدِّينِ بْنُ الْخَطِيبِ، أَبُو الْبَقَاءِ الرُّنْدِيُّ")

CHAPTERS = {
    "chapter1": ("الْفَصْلُ الْأَوَّلُ", "الصُّعُودُ"),
    "chapter2": ("الْفَصْلُ الثَّانِي", "الِازْدِهَارُ"),
    "chapter3": ("الْفَصْلُ الثَّالِثُ", "السُّقُوطُ"),
}

# صور من ويكيميديا كومنز: (اسم الملف في كومنز, نوع العرض: cover|contain)
IMAGES = {
    "alhambra_view": {
        "files": ["Granada_-_View_from_Mirador_de_San_Nicolás_-_02.jpg",
                  "Alhambra_y_Sierra_Nevada.jpg"],
        "mode": "cover", "focal": (0.52, 0.45),
    },
    "alhambra_lions": {
        "files": ["Fountain_in_Patio_de_los_Leones,_Alhambra,_16.08.14.jpg",
                  "Court_of_the_Lions,_Alhambra.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "cordoba_arches": {
        "files": ["Mosque–Cathedral_of_Córdoba_(52003090824).jpg",
                  "Colonnes_de_la_Mezquita_(8281472877).jpg"],
        "mode": "cover", "focal": (0.5, 0.48),
    },
    "cordoba_aerial": {
        "files": ["Mezquita_de_Córdoba_desde_el_aire_(Córdoba,_España).jpg",
                  "Cordoba_Cathedral_2024_-_Views_from_Guadalquivir.jpg"],
        "mode": "cover", "focal": (0.5, 0.45),
    },
    "cordoba_hall": {
        "files": ["Great_Mosque_of_Cordoba,_interior,_8th_-_10th_centuries_(38)_(29721130342).jpg",
                  "Mezquita-catedral_de_Córdoba_interior_4.jpg"],
        "mode": "cover", "focal": (0.5, 0.48),
    },
    "map_andalus732": {
        "files": ["Al-Andalus732.svg"],
        "mode": "contain",
    },
    "strait_gibraltar": {
        "files": ["STS059-238-074_Strait_of_Gibraltar.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "toledo": {
        "files": ["Toledo_(37737041515).jpg"],
        "mode": "cover", "focal": (0.5, 0.48),
    },
    "giralda": {
        "files": ["Sevilla_Cathedral_-_Giralda.jpg"],
        "mode": "cover", "focal": (0.5, 0.42),
    },
    "astrolabe": {
        "files": ["Khalili_Collection_Islamic_Art_sci_0430_back.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "medina_azahara": {
        "files": ["Ciudad_de_medina_vista_general.jpg",
                  "Arch_passage_-_Madinat_al-Zahra.JPG"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "manuscript": {
        "files": ["Treatise_on_Surgery_of_al-Zahrawi_(CBL_Ar_3172,_ff._49b-50a).jpg",
                  "Zahrawi1.png"],
        "mode": "contain",
    },
    "emirate_granada_map": {
        "files": ["Emirate_of_Granada.svg"],
        "mode": "contain",
    },
}

# الخط الزمني: say = الراوي، poem = إنشاد هادئ خلفي، pause = صمت (للبطاقات)
# كل عنصر: type, id, نص، الصورة، فجوة قبل/بعد
TIMELINE = [
    {"type": "say", "id": "A1", "img": "alhambra_view", "gap_before": 0.30, "rate": "+2%",
     "text": "سَقَطَتْ غَرْنَاطَةُ!"},
    {"type": "say", "id": "A2", "img": "alhambra_lions", "gap_before": 0.55,
     "text": "فِي الثَّانِي مِنْ يَنَايِرَ، سَنَةَ أَلْفٍ وَأَرْبَعِمِائَةٍ وَاثْنَيْنِ وَتِسْعِينَ."},
    {"type": "say", "id": "A3", "img": "cordoba_arches", "gap_before": 0.45,
     "text": "وَبِسُقُوطِهَا، انْطَفَأَ نُورٌ أَضَاءَ أُورُوبَّا ثَمَانِيَةَ قُرُونٍ."},
    {"type": "say", "id": "A4", "img": "map_andalus732", "gap_before": 0.45, "rate": "-12%",
     "text": "كَيْفَ صَعِدَ الْمُسْلِمُونَ إِلَى هُنَاكَ؟ وَكَيْفَ خَسِرُوا كُلَّ شَيْءٍ؟"},

    {"type": "poem", "id": "P1", "img": "alhambra_view", "gap_before": 0.90, "gap_after": 0.50,
     "card": "title",
     "lines": ["جَادَكَ الْغَيْثُ إِذَا الْغَيْثُ هَمَى",
               "يَا زَمَانَ الْوَصْلِ بِالْأَنْدَلُسِ",
               "لَمْ يَكُنْ وَصْلُكَ إِلَّا حُلُمًا",
               "فِي الْكَرَى أَوْ خِلْسَةَ الْمُخْتَلِسِ"]},

    {"type": "pause", "dur": 2.3, "img": "strait_gibraltar", "card": "chapter1"},

    {"type": "say", "id": "B1", "img": "strait_gibraltar", "gap_before": 0.20,
     "text": "فِي سَنَةِ إِحْدَى عَشْرَةَ وَسَبْعِمِائَةٍ، عَبَرَ طَارِقُ بْنُ زِيَادٍ الْمَضِيقَ فِي سَبْعَةِ آلَافِ مُقَاتِلٍ."},
    {"type": "say", "id": "B2", "img": "map_andalus732", "gap_before": 0.40,
     "text": "وَفِي وَادِي لَكَّةَ الْتَقَى بِجَيْشِ الْمَلِكِ لُذْرِيقَ، فَكَانَتْ مَعْرَكَةٌ غَيَّرَتْ خَرِيطَةَ الْعَالَمِ."},
    {"type": "say", "id": "B3", "img": "map_andalus732", "gap_before": 0.40,
     "text": "ثُمَّ تَوَالَتِ الْفُتُوحَاتُ، حَتَّى صَارَ مُعْظَمُ شِبْهِ الْجَزِيرَةِ الْإِيبِيرِيَّةِ دَارًا لِلْإِسْلَامِ، وَسُمِّيَتْ: الْأَنْدَلُسَ."},
    {"type": "say", "id": "B4", "img": "cordoba_aerial", "gap_before": 0.45,
     "text": "وَبَعْدَ سُقُوطِ الدَّوْلَةِ الْأُمَوِيَّةِ فِي الْمَشْرِقِ، جَاءَ عَبْدُ الرَّحْمَنِ الدَّاخِلُ، فَأَسَّسَ دَوْلَةً جَدِيدَةً، وَاخْتَارَ لَهَا عَاصِمَةً: قُرْطُبَةَ."},
    {"type": "say", "id": "B5", "img": "cordoba_arches", "gap_before": 0.40,
     "text": "وَفِي الْقَرْنِ الْعَاشِرِ، أَعْلَنَ عَبْدُ الرَّحْمَنِ الثَّالِثُ نَفْسَهُ خَلِيفَةً فِي قُرْطُبَةَ، فَصَارَتْ قِبْلَةَ الْعِلْمِ وَالتِّجَارَةِ فِي الْغَرْبِ."},

    {"type": "pause", "dur": 2.3, "img": "cordoba_hall", "card": "chapter2"},

    {"type": "say", "id": "C1", "img": "cordoba_hall", "gap_before": 0.20,
     "text": "فِي الْقَرْنِ الْعَاشِرِ، كَانَتْ قُرْطُبَةُ أَكْبَرَ مُدُنِ أُورُوبَّا، وَأَكْثَرَهَا نُورًا."},
    {"type": "say", "id": "C2", "img": "cordoba_aerial", "gap_before": 0.40,
     "text": "شَوَارِعُهَا مُبَلَّطَةٌ، وَبُيُوتُهَا مُضَاءَةٌ، وَحَمَّامَاتُهَا بِالْآلَافِ."},
    {"type": "say", "id": "C3", "img": "manuscript", "gap_before": 0.40,
     "text": "وَفِي مَكْتَبَةِ الْخَلِيفَةِ الْحَكَمِ الثَّانِي، تُرْوَى حِكَايَاتٌ عَنْ أَرْبَعِمِائَةِ أَلْفِ مُجَلَّدٍ."},
    {"type": "say", "id": "C4", "img": "toledo", "gap_before": 0.40,
     "text": "وَفِي قُرْطُبَةَ وَطُلَيْطِلَةَ، تَرْجَمَ الْعُلَمَاءُ كُتُبَ الْيُونَانِ وَالْفُرْسِ وَالْهِنْدِ، وَأَضَافُوا إِلَيْهَا الطِّبَّ وَالْفَلَكَ وَالرِّيَاضِيَّاتِ."},
    {"type": "say", "id": "C5", "img": "astrolabe", "gap_before": 0.40,
     "text": "فِي هَذِهِ الْمَدِينَةِ شَرَحَ ابْنُ رُشْدٍ أَرِسْطُو، وَطَبَّبَ الزَّهْرَاوِيُّ، وَتَحَدَّى عَبَّاسُ بْنُ فِرْنَاسَ السَّمَاءَ."},
    {"type": "say", "id": "C6", "img": "cordoba_arches", "gap_before": 0.45,
     "text": "وَحِينَ رَفَعَ الْمُسْلِمُونَ أَقْوَاسَ مَسْجِدِ قُرْطُبَةَ، حَمْرَاءَ وَبَيْضَاءَ فَوْقَ أَعْمِدَتِهَا، بَقِيَتْ آيَةً فِي الْعِمَارَةِ حَتَّى الْيَوْمِ."},
    {"type": "say", "id": "C7", "img": "medina_azahara", "gap_before": 0.40,
     "text": "وَعَلَى سَفْحِ جَبَلٍ قَرِيبٍ، بَنَوْا مَدِينَةَ الزَّهْرَاءِ: قَصْرًا يَلْمَعُ بِالرُّخَامِ وَالذَّهَبِ."},

    {"type": "poem", "id": "P2", "img": "alhambra_view", "gap_before": 0.90, "gap_after": 0.50,
     "lines": ["لِكُلِّ شَيْءٍ إِذَا مَا تَمَّ نُقْصَانُ",
               "فَلَا يُغَرَّ بِطِيبِ الْعَيْشِ إِنْسَانُ",
               "هِيَ الْأُمُورُ كَمَا شَاهَدْتُهَا دُوَلٌ",
               "مَنْ سَرَّهُ زَمَنٌ سَاءَتْهُ أَزْمَانُ"]},

    {"type": "pause", "dur": 2.3, "img": "emirate_granada_map", "card": "chapter3"},

    {"type": "say", "id": "D1", "img": "alhambra_view", "gap_before": 0.20, "rate": "-12%",
     "text": "لَكِنَّ الشَّمْسَ لَا تَبْقَى فِي السَّمَاءِ إِلَى الْأَبَدِ."},
    {"type": "say", "id": "D2", "img": "emirate_granada_map", "gap_before": 0.45,
     "text": "فِي الْقَرْنِ الْحَادِي عَشَرَ، انْقَسَمَتِ الْأَنْدَلُسُ إِلَى دُوَيْلَاتٍ يَتَقَاتَلُ أُمَرَاؤُهَا، وَسُمِّيَتْ: مُلُوكَ الطَّوَائِفِ."},
    {"type": "say", "id": "D3", "img": "toledo", "gap_before": 0.40,
     "text": "وَمِنَ الشِّمَالِ زَحَفَتِ الْمَمَالِكُ الْمَسِيحِيَّةُ. سَقَطَتْ طُلَيْطِلَةُ، ثُمَّ الْتَقَى الْجَمْعَانِ فِي مَعْرَكَةِ الْعُقَابِ، فَانْكَسَرَ الْمُوَحِّدُونَ."},
    {"type": "say", "id": "D4", "img": "giralda", "gap_before": 0.40,
     "text": "ثُمَّ سَقَطَتْ قُرْطُبَةُ، ثُمَّ إِشْبِيلِيَّةُ، وَبَقِيَتْ غَرْنَاطَةُ وَحْدَهَا تَحْمِلُ الشُّعْلَةَ الْأَخِيرَةَ وَرَاءَ أَسْوَارِ قَصْرِ الْحَمْرَاءِ."},
    {"type": "say", "id": "D5", "img": "alhambra_lions", "gap_before": 0.45, "rate": "-10%",
     "text": "حَتَّى جَاءَ ذَلِكَ الْيَوْمُ: فَسُلِّمَتِ الْمَفَاتِيحُ، وَرُفِعَتِ الرَّايَةُ الْأَخِيرَةُ."},

    {"type": "poem", "id": "P3", "img": "alhambra_lions", "gap_before": 0.90, "gap_after": 0.50,
     "lines": ["وَلِلْحَوَادِثِ سُلْوَانٌ يُهَوِّنُهَا",
               "وَمَا لِمَا حَلَّ بِالْإِسْلَامِ سُلْوَانُ",
               "دَهَى الْجَزِيرَةَ أَمْرٌ لَا عَزَاءَ لَهُ",
               "هَوَى لَهُ أُحُدٌ وَانْهَدَّ ثَهْلَانُ"]},

    {"type": "say", "id": "E1", "img": "alhambra_view", "gap_before": 0.80,
     "text": "ثَمَانِيَةُ قُرُونٍ مِنَ الْعِلْمِ وَالْعِمَارَةِ، انْتَهَتْ فِي صَبَاحٍ وَاحِدٍ."},
    {"type": "say", "id": "E2", "img": "cordoba_arches", "gap_before": 0.45,
     "text": "وَلَكِنَّ الْأَنْدَلُسَ لَمْ تَمُتْ كُلَّهَا: أَقْوَاسُ قُرْطُبَةَ مَا زَالَتْ قَائِمَةً، وَالْكَلِمَاتُ الْعَرَبِيَّةُ مَا زَالَتْ فِي اللُّغَةِ الْإِسْبَانِيَّةِ، وَالْقِصَّةُ مَا زَالَتْ تُرْوَى."},
    {"type": "say", "id": "E3", "img": "cordoba_aerial", "gap_before": 0.45, "rate": "-3%",
     "text": "فَهَلْ تَعْلَمُ أَيَّ كَلِمَةٍ إِسْبَانِيَّةٍ جَاءَتْ مِنَ الْعَرَبِيَّةِ؟"},

    {"type": "poem", "id": "P4", "img": "alhambra_view", "gap_before": 0.90, "gap_after": 2.00,
     "card": "end",
     "lines": ["جَادَكَ الْغَيْثُ إِذَا الْغَيْثُ هَمَى",
               "يَا زَمَانَ الْوَصْلِ بِالْأَنْدَلُسِ",
               "لَمْ يَكُنْ وَصْلُكَ إِلَّا حُلُمًا",
               "فِي الْكَرَى أَوْ خِلْسَةَ الْمُخْتَلِسِ"]},
]

# أصوات مرشحة للراوي (نأخذ الأعمق) وأصوات مرشحة للإنشاء الشعري الهادئ
NARRATOR_VOICES = [
    "ar-SA-HamedNeural",
    "ar-OM-AbdullahNeural",
    "ar-EG-ShakirNeural",
    "ar-LB-RamiNeural",
    "ar-AE-HamdanNeural",
    "ar-DZ-IsmaelNeural",
    "ar-KW-FahedNeural",
]
POEM_VOICES = [
    "ar-SY-LaithNeural",
    "ar-MA-JamalNeural",
    "ar-JO-TaimNeural",
    "ar-BH-AliNeural",
    "ar-IQ-BasselNeural",
    "ar-YE-SalehNeural",
    "ar-EG-ShakirNeural",
    "ar-LB-RamiNeural",
]
VOICE_TEST_TEXT = "فِي سَنَةِ إِحْدَى عَشْرَةَ وَسَبْعِمِائَةٍ، عَبَرَ طَارِقُ بْنُ زِيَادٍ الْمَضِيقَ فِي سَبْعَةِ آلَافِ مُقَاتِلٍ."
NARRATOR_RATE = "-6%"
NARRATOR_PITCH = "-6Hz"
POEM_RATE = "-10%"
POEM_PITCH = "-2Hz"
POEM_GAIN = 0.40
