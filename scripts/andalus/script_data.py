# -*- coding: utf-8 -*-
"""محتوى فيلم «قصة الأندلس: صعود، ازدهار، سقوط» — نصّ مشكول كاملاً (v2)."""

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

# صور من ويكيميديا كومنز: (قائمة الملفات كبدائل، نوع العرض: cover|contain، نقطة التركيز)
IMAGES = {
    "alhambra_view": {
        "files": ["Granada_-_View_from_Mirador_de_San_Nicolás_-_02.jpg"],
        "mode": "cover", "focal": (0.52, 0.45),
    },
    "alhambra_lions": {
        "files": ["Patio_de_los_leones.jpg"],
        "mode": "cover", "focal": (0.5, 0.45),
    },
    "lions_fountain": {
        "files": ["Fountain_in_Patio_de_los_Leones,_Alhambra,_16.08.14.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "myrtles": {
        "files": ["Patio_de_los_Arrayanes_Alhambra_Spain_(cropped).jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "alcazaba": {
        "files": ["Alcazaba_Alhambra_Grenade_Espagne.jpg"],
        "mode": "cover", "focal": (0.5, 0.55),
    },
    "alhambra_sunset": {
        "files": ["Alhambra_at_sunset.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "alhambra_dusk": {
        "files": ["Alhambra_at_dusk.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "alhambra_night": {
        "files": ["Alhambra_at_night.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "generalife": {
        "files": ["Patio_de_la_Acequia_(Generalife)_-_DSC07863_(slightly_cropped_and_sharpened).jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "granada_city": {
        "files": ["Granada_(25987961022).jpg"],
        "mode": "cover", "focal": (0.5, 0.45),
    },
    "sierra_nevada": {
        "files": ["Sierra_Nevada_desde_el_embalse_del_Cubillas,_en_Atarfe_(Granada).jpg"],
        "mode": "cover", "focal": (0.5, 0.45),
    },
    "cordoba_arches": {
        "files": ["Mezquita-catedral_de_Córdoba_interior_16.jpg"],
        "mode": "cover", "focal": (0.5, 0.48),
    },
    "cordoba_hall": {
        "files": ["Mezquita-catedral_de_Córdoba_interior_4.jpg"],
        "mode": "cover", "focal": (0.5, 0.48),
    },
    "cordoba_arches_v": {
        "files": ["Mezquita-catedral_de_Córdoba_interior_13.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "cordoba_arches_v2": {
        "files": ["Mezquita-catedral_de_Córdoba_interior_11.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "cordoba_aerial": {
        "files": ["Mezquita_de_Córdoba_desde_el_aire_(Córdoba,_España).jpg"],
        "mode": "cover", "focal": (0.5, 0.45),
    },
    "cordoba_night": {
        "files": ["Mezquita-catedral_de_Córdoba_de_noche,_Córdoba_(España).jpg"],
        "mode": "cover", "focal": (0.5, 0.45),
    },
    "cordoba_city": {
        "files": ["Córdoba_aerial_2.jpg"],
        "mode": "cover", "focal": (0.5, 0.45),
    },
    "roman_bridge": {
        "files": ["Puente_Romano_Cordoba.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "guadalquivir": {
        "files": ["Guadalquivir1.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "calleja": {
        "files": ["Cordoba-28_(48026695918).jpg"],
        "mode": "cover", "focal": (0.5, 0.45),
    },
    "hammam": {
        "files": ["Baños_árabes_Hammam_al_Ándalus,_Málaga,_España,_2023-05-20,_DD_135-137_HDR.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "alcazar_cordoba": {
        "files": ["Cordoba-6_(48026780817).jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "alcazar_seville": {
        "files": ["Sevilla-2-2_(48040287512)-edit.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "seville_cathedral": {
        "files": ["Sevilla_Cathedral_-_Southeast.jpg"],
        "mode": "cover", "focal": (0.5, 0.45),
    },
    "giralda": {
        "files": ["Sevilla_Cathedral_-_Giralda.jpg"],
        "mode": "cover", "focal": (0.5, 0.4),
    },
    "toledo": {
        "files": ["Toledo_(37737041515).jpg"],
        "mode": "cover", "focal": (0.5, 0.48),
    },
    "cristo_luz": {
        "files": ["Cristo_de_la_Luz_2025_Façade.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "aljaferia": {
        "files": ["Aljafería_Palace.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "map_andalus732": {
        "files": ["Al-Andalus732.svg"],
        "mode": "contain",
    },
    "caliphate_map": {
        "files": ["Caliphate_of_Córdoba_under_Almanzor_-_1000_CE.png"],
        "mode": "contain",
    },
    "almohad_map": {
        "files": ["Almohad_dynasty_en.svg"],
        "mode": "contain",
    },
    "taifas_map": {
        "files": ["Taifas2.gif"],
        "mode": "contain",
    },
    "emirate_granada_map": {
        "files": ["Emirate_of_Granada.svg"],
        "mode": "contain",
    },
    "strait_gibraltar": {
        "files": ["STS059-238-074_Strait_of_Gibraltar.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "guadalete": {
        "files": ["Guadalete_-_P1420760.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "astrolabe": {
        "files": ["Khalili_Collection_Islamic_Art_sci_0430_back.jpg"],
        "mode": "contain",
    },
    "manuscript": {
        "files": ["Treatise_on_Surgery_of_al-Zahrawi_(CBL_Ar_3172,_ff._49b-50a).jpg"],
        "mode": "contain",
    },
    "manuscript_medical": {
        "files": ["Tratado_médico_de_Al-Katanni.jpg"],
        "mode": "contain",
    },
    "manuscript_folio": {
        "files": ["Folio_from_a_Ten_Volume_Qur'an.jpg"],
        "mode": "contain",
    },
    "manuscript_map": {
        "files": ["Book-of-Curiosities-Bodleian.jpg"],
        "mode": "contain",
    },
    "medina_azahara": {
        "files": ["Ciudad_de_medina_vista_general.jpg"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
    "medina_arch": {
        "files": ["Arch_passage_-_Madinat_al-Zahra.JPG"],
        "mode": "cover", "focal": (0.5, 0.5),
    },
}

# الخط الزمني: say = الراوي، poem = إنشاد هادئ خلفي، pause = صمت (للبطاقات)
# كل عنصر: type, id, نص، صور (قائمة مفاتيح IMAGES تتوزع على مشاهد 2–4 ثوانٍ)، فجوة قبل/بعد
TIMELINE = [
    {"type": "say", "id": "A1", "imgs": ["alhambra_view"], "gap_before": 0.30,
     "text": "سَقَطَتْ غَرْنَاطَةُ!"},
    {"type": "say", "id": "A2", "imgs": ["alhambra_lions", "alcazaba"], "gap_before": 0.55,
     "text": "فِي الثَّانِي مِنْ يَنَايِرَ، سَنَةَ أَلْفٍ وَأَرْبَعِمِائَةٍ وَاثْنَيْنِ وَتِسْعِينَ."},
    {"type": "say", "id": "A3", "imgs": ["cordoba_arches", "cordoba_arches_v"], "gap_before": 0.45,
     "text": "وَبِسُقُوطِهَا، انْطَفَأَ نُورٌ أَضَاءَ أُورُوبَّا ثَمَانِيَةَ قُرُونٍ."},
    {"type": "say", "id": "A4", "imgs": ["map_andalus732", "strait_gibraltar"], "gap_before": 0.45,
     "text": "كَيْفَ صَعِدَ الْمُسْلِمُونَ إِلَى هُنَاكَ؟ وَكَيْفَ خَسِرُوا كُلَّ شَيْءٍ؟"},

    {"type": "poem", "id": "P1", "imgs": ["alhambra_view", "alhambra_sunset", "lions_fountain"],
     "gap_before": 0.90, "gap_after": 0.50, "card": "title",
     "lines": ["جَادَكَ الْغَيْثُ إِذَا الْغَيْثُ هَمَى",
               "يَا زَمَانَ الْوَصْلِ بِالْأَنْدَلُسِ",
               "لَمْ يَكُنْ وَصْلُكَ إِلَّا حُلُمًا",
               "فِي الْكَرَى أَوْ خِلْسَةَ الْمُخْتَلِسِ"]},

    {"type": "pause", "dur": 2.3, "imgs": ["strait_gibraltar"], "card": "chapter1"},

    {"type": "say", "id": "B1", "imgs": ["strait_gibraltar", "sierra_nevada"], "gap_before": 0.20,
     "text": "فِي سَنَةِ إِحْدَى عَشْرَةَ وَسَبْعِمِائَةٍ، عَبَرَ طَارِقُ بْنُ زِيَادٍ الْمَضِيقَ فِي سَبْعَةِ آلَافِ مُقَاتِلٍ."},
    {"type": "say", "id": "B2", "imgs": ["guadalete", "map_andalus732"], "gap_before": 0.40,
     "text": "وَفِي وَادِي لَكَّةَ الْتَقَى بِجَيْشِ الْمَلِكِ لُذْرِيقَ، فَكَانَتْ مَعْرَكَةٌ غَيَّرَتْ خَرِيطَةَ الْعَالَمِ."},
    {"type": "say", "id": "B3", "imgs": ["map_andalus732", "cordoba_aerial"], "gap_before": 0.40,
     "text": "ثُمَّ تَوَالَتِ الْفُتُوحَاتُ، حَتَّى صَارَ مُعْظَمُ شِبْهِ الْجَزِيرَةِ الْإِيبِيرِيَّةِ دَارًا لِلْإِسْلَامِ، وَسُمِّيَتْ: الْأَنْدَلُسَ."},
    {"type": "say", "id": "B4", "imgs": ["cordoba_aerial", "roman_bridge", "guadalquivir"],
     "gap_before": 0.45,
     "text": "وَبَعْدَ سُقُوطِ الدَّوْلَةِ الْأُمَوِيَّةِ فِي الْمَشْرِقِ، جَاءَ عَبْدُ الرَّحْمَنِ الدَّاخِلُ، فَأَسَّسَ دَوْلَةً جَدِيدَةً، وَاخْتَارَ لَهَا عَاصِمَةً: قُرْطُبَةَ."},
    {"type": "say", "id": "B5", "imgs": ["caliphate_map", "medina_azahara", "cordoba_night"],
     "gap_before": 0.40,
     "text": "وَفِي الْقَرْنِ الْعَاشِرِ، أَعْلَنَ عَبْدُ الرَّحْمَنِ الثَّالِثُ نَفْسَهُ خَلِيفَةً فِي قُرْطُبَةَ، فَصَارَتْ قِبْلَةَ الْعِلْمِ وَالتِّجَارَةِ فِي الْغَرْبِ."},

    {"type": "pause", "dur": 2.3, "imgs": ["cordoba_hall"], "card": "chapter2"},

    {"type": "say", "id": "C1", "imgs": ["cordoba_hall", "cordoba_night"], "gap_before": 0.20,
     "text": "فِي الْقَرْنِ الْعَاشِرِ، كَانَتْ قُرْطُبَةُ أَكْبَرَ مُدُنِ أُورُوبَّا، وَأَكْثَرَهَا نُورًا."},
    {"type": "say", "id": "C2", "imgs": ["calleja", "hammam", "alcazar_cordoba"], "gap_before": 0.40,
     "text": "شَوَارِعُهَا مُبَلَّطَةٌ، وَبُيُوتُهَا مُضَاءَةٌ، وَحَمَّامَاتُهَا بِالْآلَافِ."},
    {"type": "say", "id": "C3", "imgs": ["manuscript_folio", "manuscript", "manuscript_medical"],
     "gap_before": 0.40,
     "text": "وَفِي مَكْتَبَةِ الْخَلِيفَةِ الْحَكَمِ الثَّانِي، تُرْوَى حِكَايَاتٌ عَنْ أَرْبَعِمِائَةِ أَلْفِ مُجَلَّدٍ."},
    {"type": "say", "id": "C4", "imgs": ["toledo", "manuscript_map", "astrolabe"], "gap_before": 0.40,
     "text": "وَفِي قُرْطُبَةَ وَطُلَيْطِلَةَ، تَرْجَمَ الْعُلَمَاءُ كُتُبَ الْيُونَانِ وَالْفُرْسِ وَالْهِنْدِ، وَأَضَافُوا إِلَيْهَا الطِّبَّ وَالْفَلَكَ وَالرِّيَاضِيَّاتِ."},
    {"type": "say", "id": "C5", "imgs": ["astrolabe", "manuscript", "manuscript_medical"],
     "gap_before": 0.40,
     "text": "فِي هَذِهِ الْمَدِينَةِ شَرَحَ ابْنُ رُشْدٍ أَرِسْطُو، وَطَبَّبَ الزَّهْرَاوِيُّ، وَتَحَدَّى عَبَّاسُ بْنُ فِرْنَاسَ السَّمَاءَ."},
    {"type": "say", "id": "C6", "imgs": ["cordoba_arches", "cordoba_arches_v", "cordoba_arches_v2"],
     "gap_before": 0.45,
     "text": "وَحِينَ رَفَعَ الْمُسْلِمُونَ أَقْوَاسَ مَسْجِدِ قُرْطُبَةَ، حَمْرَاءَ وَبَيْضَاءَ فَوْقَ أَعْمِدَتِهَا، بَقِيَتْ آيَةً فِي الْعِمَارَةِ حَتَّى الْيَوْمِ."},
    {"type": "say", "id": "C7", "imgs": ["medina_azahara", "medina_arch"], "gap_before": 0.40,
     "text": "وَعَلَى سَفْحِ جَبَلٍ قَرِيبٍ، بَنَوْا مَدِينَةَ الزَّهْرَاءِ: قَصْرًا يَلْمَعُ بِالرُّخَامِ وَالذَّهَبِ."},

    {"type": "poem", "id": "P2", "imgs": ["myrtles", "alhambra_lions", "generalife"],
     "gap_before": 0.90, "gap_after": 0.50,
     "lines": ["لِكُلِّ شَيْءٍ إِذَا مَا تَمَّ نُقْصَانُ",
               "فَلَا يُغَرَّ بِطِيبِ الْعَيْشِ إِنْسَانُ",
               "هِيَ الْأُمُورُ كَمَا شَاهَدْتُهَا دُوَلٌ",
               "مَنْ سَرَّهُ زَمَنٌ سَاءَتْهُ أَزْمَانُ"]},

    {"type": "pause", "dur": 2.3, "imgs": ["emirate_granada_map"], "card": "chapter3"},

    {"type": "say", "id": "D1", "imgs": ["alhambra_sunset", "alhambra_dusk"], "gap_before": 0.20,
     "text": "لَكِنَّ الشَّمْسَ لَا تَبْقَى فِي السَّمَاءِ إِلَى الْأَبَدِ."},
    {"type": "say", "id": "D2", "imgs": ["taifas_map", "aljaferia", "emirate_granada_map"],
     "gap_before": 0.45,
     "text": "فِي الْقَرْنِ الْحَادِي عَشَرَ، انْقَسَمَتِ الْأَنْدَلُسُ إِلَى دُوَيْلَاتٍ يَتَقَاتَلُ أُمَرَاؤُهَا، وَسُمِّيَتْ: مُلُوكَ الطَّوَائِفِ."},
    {"type": "say", "id": "D3", "imgs": ["toledo", "cristo_luz", "almohad_map"], "gap_before": 0.40,
     "text": "وَمِنَ الشِّمَالِ زَحَفَتِ الْمَمَالِكُ الْمَسِيحِيَّةُ. سَقَطَتْ طُلَيْطِلَةُ، ثُمَّ الْتَقَى الْجَمْعَانِ فِي مَعْرَكَةِ الْعُقَابِ، فَانْكَسَرَ الْمُوَحِّدُونَ."},
    {"type": "say", "id": "D4", "imgs": ["cordoba_city", "seville_cathedral", "giralda", "alcazaba"],
     "gap_before": 0.40,
     "text": "ثُمَّ سَقَطَتْ قُرْطُبَةُ، ثُمَّ إِشْبِيلِيَّةُ، وَبَقِيَتْ غَرْنَاطَةُ وَحْدَهَا تَحْمِلُ الشُّعْلَةَ الْأَخِيرَةَ وَرَاءَ أَسْوَارِ قَصْرِ الْحَمْرَاءِ."},
    {"type": "say", "id": "D5", "imgs": ["alcazaba", "alhambra_lions", "lions_fountain"],
     "gap_before": 0.45,
     "text": "حَتَّى جَاءَ ذَلِكَ الْيَوْمُ: فَسُلِّمَتِ الْمَفَاتِيحُ، وَرُفِعَتِ الرَّايَةُ الْأَخِيرَةُ."},

    {"type": "poem", "id": "P3", "imgs": ["alhambra_night", "alhambra_lions", "alcazaba"],
     "gap_before": 0.90, "gap_after": 0.50,
     "lines": ["وَلِلْحَوَادِثِ سُلْوَانٌ يُهَوِّنُهَا",
               "وَمَا لِمَا حَلَّ بِالْإِسْلَامِ سُلْوَانُ",
               "دَهَى الْجَزِيرَةَ أَمْرٌ لَا عَزَاءَ لَهُ",
               "هَوَى لَهُ أُحُدٌ وَانْهَدَّ ثَهْلَانُ"]},

    {"type": "say", "id": "E1", "imgs": ["alhambra_dusk", "alhambra_view"], "gap_before": 0.80,
     "text": "ثَمَانِيَةُ قُرُونٍ مِنَ الْعِلْمِ وَالْعِمَارَةِ، انْتَهَتْ فِي صَبَاحٍ وَاحِدٍ."},
    {"type": "say", "id": "E2", "imgs": ["cordoba_arches", "cordoba_arches_v", "myrtles"],
     "gap_before": 0.45,
     "text": "وَلَكِنَّ الْأَنْدَلُسَ لَمْ تَمُتْ كُلَّهَا: أَقْوَاسُ قُرْطُبَةَ مَا زَالَتْ قَائِمَةً، وَالْكَلِمَاتُ الْعَرَبِيَّةُ مَا زَالَتْ فِي اللُّغَةِ الْإِسْبَانِيَّةِ، وَالْقِصَّةُ مَا زَالَتْ تُرْوَى."},
    {"type": "say", "id": "E3", "imgs": ["cordoba_aerial", "cordoba_city"], "gap_before": 0.45,
     "text": "فَهَلْ تَعْلَمُ أَيَّ كَلِمَةٍ إِسْبَانِيَّةٍ جَاءَتْ مِنَ الْعَرَبِيَّةِ؟"},

    {"type": "poem", "id": "P4", "imgs": ["alhambra_view", "alhambra_sunset"],
     "gap_before": 0.90, "gap_after": 2.00, "card": "end",
     "lines": ["جَادَكَ الْغَيْثُ إِذَا الْغَيْثُ هَمَى",
               "يَا زَمَانَ الْوَصْلِ بِالْأَنْدَلُسِ",
               "لَمْ يَكُنْ وَصْلُكَ إِلَّا حُلُمًا",
               "فِي الْكَرَى أَوْ خِلْسَةَ الْمُخْتَلِسِ"]},
]

POEM_GAIN = 0.40
