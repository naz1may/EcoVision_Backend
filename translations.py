# translations.py

MESSAGES = {
    "scab": {
        "ru": {
            "status": "Обнаружены визуальные признаки проблемы",
            "diagnosis": "Тёмная пятнистость листа декоративной яблони",
            "symptom": (
                "На листе заметны тёмные округлые пятна и участки с изменённой текстурой. "
                "Для EcoVision это считается визуальным индикатором возможного стресса городского дерева."
            ),
            "rec": (
                "Зафиксируйте дерево на карте мониторинга. Рекомендуется передать фото специалисту "
                "по озеленению или арбористу для подтверждения состояния дерева."
            )
        },
        "en": {
            "status": "Visual issue signs detected",
            "diagnosis": "Dark leaf spotting on ornamental apple tree",
            "symptom": (
                "Dark circular spots and texture changes are visible on the leaf. "
                "For EcoVision, this is treated as a visual indicator of possible urban tree stress."
            ),
            "rec": (
                "Mark the tree on the monitoring map. Send the photo to a greenery specialist "
                "or arborist for condition confirmation."
            )
        }
    },

    "rust": {
        "ru": {
            "status": "Обнаружены визуальные признаки проблемы",
            "diagnosis": "Ржавчинные признаки на листе декоративной яблони",
            "symptom": (
                "На листе заметны оранжевые или ржавчинные участки. В городском мониторинге "
                "это может указывать на ухудшение состояния дерева или необходимость дополнительного осмотра."
            ),
            "rec": (
                "Добавьте дерево в список объектов для проверки. Рекомендуется осмотр специалистом "
                "по городскому озеленению, особенно если похожие признаки есть на нескольких деревьях рядом."
            )
        },
        "en": {
            "status": "Visual issue signs detected",
            "diagnosis": "Rust-like signs on ornamental apple leaf",
            "symptom": (
                "Orange or rust-colored areas are visible on the leaf. In urban monitoring, "
                "this may indicate tree stress or the need for additional inspection."
            ),
            "rec": (
                "Add the tree to the inspection list. A greenery specialist should review it, "
                "especially if similar signs appear on nearby trees."
            )
        }
    },

    "powdery_mildew": {
        "ru": {
            "status": "Обнаружены визуальные признаки проблемы",
            "diagnosis": "Белый налёт на листе декоративной яблони",
            "symptom": (
                "На поверхности листа заметен белый порошкообразный налёт. Это визуальный признак, "
                "который может указывать на стресс или возможное поражение городского дерева."
            ),
            "rec": (
                "Сохраните результат в истории мониторинга и передайте изображение специалисту. "
                "При повторении признаков на участке рекомендуется обследовать группу деревьев."
            )
        },
        "en": {
            "status": "Visual issue signs detected",
            "diagnosis": "White powder-like coating on ornamental apple leaf",
            "symptom": (
                "A white powder-like coating is visible on the leaf surface. This may indicate "
                "stress or possible damage in an urban tree."
            ),
            "rec": (
                "Save the result in monitoring history and send the image to a specialist. "
                "If signs repeat in the area, inspect the tree group."
            )
        }
    },

    "frog_eye_leaf_spot": {
        "ru": {
            "status": "Обнаружены визуальные признаки проблемы",
            "diagnosis": "Круговая пятнистость листа декоративной яблони",
            "symptom": (
                "На листе заметны округлые коричневые пятна со светлым центром. "
                "EcoVision отмечает такой результат как визуальный риск для городского дерева."
            ),
            "rec": (
                "Отметьте дерево на карте и добавьте его в план повторного наблюдения. "
                "Рекомендуется повторить фотофиксацию через 7–14 дней."
            )
        },
        "en": {
            "status": "Visual issue signs detected",
            "diagnosis": "Circular leaf spotting on ornamental apple tree",
            "symptom": (
                "Circular brown spots with lighter centers are visible. EcoVision marks this "
                "as a visual risk indicator for an urban tree."
            ),
            "rec": (
                "Mark the tree on the map and add it to the follow-up monitoring plan. "
                "Repeat photo observation in 7–14 days."
            )
        }
    },

    "complex": {
        "ru": {
            "status": "Требуется внимание специалиста",
            "diagnosis": "Смешанные визуальные признаки стресса дерева",
            "symptom": (
                "На листе наблюдается несколько типов визуальных аномалий одновременно. "
                "Это может указывать на комплексное ухудшение состояния декоративного городского дерева."
            ),
            "rec": (
                "Рекомендуется приоритетная проверка дерева специалистом по озеленению. "
                "Если признаки повторяются на участке, стоит обследовать всю группу деревьев."
            )
        },
        "en": {
            "status": "Specialist attention required",
            "diagnosis": "Mixed visual signs of tree stress",
            "symptom": (
                "Multiple visual anomalies are visible on the leaf at the same time. "
                "This may indicate complex decline in an ornamental urban tree."
            ),
            "rec": (
                "Priority inspection by a greenery specialist is recommended. "
                "If signs repeat in the area, inspect the entire tree group."
            )
        }
    },

    "healthy": {
        "ru": {
            "status": "Серьёзных визуальных отклонений не обнаружено",
            "diagnosis": "Лист декоративной яблони выглядит стабильным",
            "symptom": (
                "На изображении не обнаружены выраженные визуальные признаки стресса или поражения. "
                "Результат можно использовать как контрольную точку в истории мониторинга."
            ),
            "rec": (
                "Сохраните изображение в истории наблюдений. При необходимости повторите проверку "
                "в следующем цикле мониторинга городской зелёной зоны."
            )
        },
        "en": {
            "status": "No serious visual anomalies detected",
            "diagnosis": "Ornamental apple leaf appears stable",
            "symptom": (
                "No strong visual signs of stress or damage were detected. "
                "The result can be used as a baseline point in monitoring history."
            ),
            "rec": (
                "Save the image in observation history. Repeat inspection during the next "
                "urban greenery monitoring cycle if needed."
            )
        }
    },

    "unknown": {
        "ru": {
            "status": "Анализ затруднён",
            "diagnosis": "Не удалось уверенно определить состояние дерева",
            "symptom": (
                "Изображение может быть недостаточно чётким, слишком тёмным или объект может не подходить "
                "для пилотной модели декоративных яблонь."
            ),
            "rec": (
                "Попробуйте загрузить более чёткое фото листа или кроны. Для точной оценки "
                "состояния дерева рекомендуется осмотр специалистом."
            )
        },
        "en": {
            "status": "Analysis is difficult",
            "diagnosis": "Tree condition could not be confidently determined",
            "symptom": (
                "The image may be unclear, too dark, or the object may not fit the ornamental "
                "apple tree pilot model."
            ),
            "rec": (
                "Try uploading a clearer photo of the leaf or crown. Specialist inspection is "
                "recommended for accurate tree condition assessment."
            )
        }
    },

    "scab frog_eye_leaf_spot": {
        "ru": {
            "status": "Обнаружено несколько визуальных признаков",
            "diagnosis": "Тёмная и круговая пятнистость листа",
            "symptom": (
                "На листе одновременно заметны тёмные пятна и округлые участки со светлым центром. "
                "Это может указывать на выраженный стресс декоративного городского дерева."
            ),
            "rec": (
                "Отметьте дерево как объект повышенного внимания. Рекомендуется проверка специалистом "
                "и повторный мониторинг соседних деревьев."
            )
        },
        "en": {
            "status": "Multiple visual signs detected",
            "diagnosis": "Dark and circular leaf spotting",
            "symptom": (
                "Dark spots and circular light-centered areas are visible at the same time. "
                "This may indicate significant stress in an ornamental urban tree."
            ),
            "rec": (
                "Mark the tree as a priority object. Specialist review and follow-up monitoring "
                "of nearby trees are recommended."
            )
        }
    },

    "scab frog_eye_leaf_spot complex": {
        "ru": {
            "status": "Высокий визуальный риск",
            "diagnosis": "Комплексная пятнистость листа декоративной яблони",
            "symptom": (
                "Лист имеет множественные пятна и зоны повреждения. Для городской службы это сигнал "
                "к приоритетной проверке дерева."
            ),
            "rec": (
                "Добавьте объект в список срочного осмотра. Рекомендуется оценить состояние дерева "
                "и соседних насаждений."
            )
        },
        "en": {
            "status": "High visual risk",
            "diagnosis": "Complex leaf spotting on ornamental apple tree",
            "symptom": (
                "The leaf has multiple spots and damaged areas. For city services, this is a signal "
                "for priority inspection."
            ),
            "rec": (
                "Add the object to the urgent inspection list. Assess the tree and nearby greenery."
            )
        }
    },

    "rust frog_eye_leaf_spot": {
        "ru": {
            "status": "Обнаружено несколько визуальных признаков",
            "diagnosis": "Ржавчинные признаки и круговая пятнистость",
            "symptom": (
                "На листе заметны ржавчинные участки и округлые пятна. Это может указывать "
                "на ухудшение состояния декоративного городского дерева."
            ),
            "rec": (
                "Рекомендуется проверка специалистом по озеленению и повторная фотофиксация через 7–14 дней."
            )
        },
        "en": {
            "status": "Multiple visual signs detected",
            "diagnosis": "Rust-like signs and circular leaf spotting",
            "symptom": (
                "Rust-colored areas and circular spots are visible on the leaf. This may indicate "
                "decline in an ornamental urban tree."
            ),
            "rec": (
                "Greenery specialist review and repeated photo observation in 7–14 days are recommended."
            )
        }
    },

    "rust complex": {
        "ru": {
            "status": "Требуется внимание специалиста",
            "diagnosis": "Ржавчинные признаки с дополнительными аномалиями",
            "symptom": (
                "На листе заметны ржавчинные участки на фоне общего ухудшения визуального состояния."
            ),
            "rec": (
                "Отметьте объект на карте мониторинга и передайте данные специалисту по городскому озеленению."
            )
        },
        "en": {
            "status": "Specialist attention required",
            "diagnosis": "Rust-like signs with additional anomalies",
            "symptom": (
                "Rust-colored areas are visible together with general visual decline."
            ),
            "rec": (
                "Mark the object on the monitoring map and send the data to an urban greenery specialist."
            )
        }
    },

    "frog_eye_leaf_spot complex": {
        "ru": {
            "status": "Прогрессирующие визуальные признаки",
            "diagnosis": "Осложнённая круговая пятнистость",
            "symptom": (
                "На листе заметны множественные округлые пятна, местами объединяющиеся в более крупные зоны."
            ),
            "rec": (
                "Рекомендуется приоритетная проверка дерева и повторное обследование участка."
            )
        },
        "en": {
            "status": "Progressing visual signs",
            "diagnosis": "Complicated circular leaf spotting",
            "symptom": (
                "Multiple circular spots are visible, some merging into larger areas."
            ),
            "rec": (
                "Priority tree inspection and repeated area monitoring are recommended."
            )
        }
    },

    "powdery_mildew complex": {
        "ru": {
            "status": "Выраженные визуальные признаки проблемы",
            "diagnosis": "Плотный белый налёт и деформация листа",
            "symptom": (
                "На листе заметен плотный белый налёт, сопровождающийся изменением формы или текстуры."
            ),
            "rec": (
                "Рекомендуется осмотр специалистом. При массовом повторении признаков нужно проверить всю зелёную зону."
            )
        },
        "en": {
            "status": "Strong visual issue signs",
            "diagnosis": "Dense white coating and leaf deformation",
            "symptom": (
                "A dense white coating is visible together with shape or texture changes."
            ),
            "rec": (
                "Specialist inspection is recommended. If signs repeat widely, inspect the entire green area."
            )
        }
    },

    # Waste AI labels — сейчас для demo/fallback, потом пригодятся для обученной модели мусора.

    "waste_pile": {
        "ru": {
            "status": "Обнаружена потенциальная зона загрязнения",
            "diagnosis": "Скопление мусора",
            "symptom": (
                "На изображении заметна группа объектов, похожих на отходы или несанкционированное скопление мусора."
            ),
            "rec": (
                "Добавьте точку на карту экологических рисков и передайте участок на проверку ответственной городской службе."
            )
        },
        "en": {
            "status": "Potential pollution zone detected",
            "diagnosis": "Waste accumulation",
            "symptom": (
                "The image contains a group of objects that look like waste or an unauthorized trash accumulation."
            ),
            "rec": (
                "Add the point to the environmental risk map and send the area for responsible city service inspection."
            )
        }
    },

    "urban_waste": {
        "ru": {
            "status": "Обнаружены признаки загрязнения",
            "diagnosis": "Мусор на городской территории",
            "symptom": (
                "На изображении присутствуют объекты, похожие на мусор в общественном пространстве."
            ),
            "rec": (
                "Зафиксируйте участок и добавьте его в список зон для уборки или повторного обследования."
            )
        },
        "en": {
            "status": "Pollution signs detected",
            "diagnosis": "Waste in urban area",
            "symptom": (
                "Objects that look like waste are visible in the public space."
            ),
            "rec": (
                "Record the area and add it to the cleanup or follow-up inspection list."
            )
        }
    },

    "possible_waste": {
        "ru": {
            "status": "Возможный объект загрязнения",
            "diagnosis": "Единичный объект, похожий на мусор",
            "symptom": (
                "На изображении заметен объект, который может быть мусором. Уровень риска предварительно низкий."
            ),
            "rec": (
                "Сохраните результат как наблюдение. При повторении подобных объектов на участке проведите проверку."
            )
        },
        "en": {
            "status": "Possible pollution object",
            "diagnosis": "Single object that may be waste",
            "symptom": (
                "The image contains an object that may be waste. The preliminary risk level is low."
            ),
            "rec": (
                "Save the result as an observation. If similar objects repeat in the area, perform an inspection."
            )
        }
    },

    "no_visible_waste": {
        "ru": {
            "status": "Явных признаков мусора не обнаружено",
            "diagnosis": "Зона выглядит чистой",
            "symptom": (
                "Система не обнаружила выраженных объектов, похожих на мусор или скопление отходов."
            ),
            "rec": (
                "Можно сохранить изображение как контрольную точку мониторинга территории."
            )
        },
        "en": {
            "status": "No visible waste detected",
            "diagnosis": "Area appears clean",
            "symptom": (
                "The system did not detect clear objects that look like waste or waste accumulation."
            ),
            "rec": (
                "The image can be saved as a baseline monitoring point for the territory."
            )
        }
    }
}