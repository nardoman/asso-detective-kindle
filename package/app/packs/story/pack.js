ACEDET.addPack({
 "format": 1,
 "id": "story",
 "version": [
  1,
  0,
  0
 ],
 "stories": [
  {
   "id": "opera",
   "order": 1,
   "episodes": [
    "ep1"
   ]
  }
 ],
 "cases": [
  {
   "id": "ep1",
   "order": 1,
   "chars": {
    "ace": {
     "seat": "defense",
     "x": [
      "normal",
      "confident",
      "sweat",
      "point"
     ]
    },
    "student": {
     "seat": "defense",
     "x": [
      "normal",
      "blush",
      "happy",
      "cry"
     ]
    },
    "singer": {
     "seat": "defense",
     "x": [
      "normal",
      "nervous",
      "sing",
      "happy"
     ]
    },
    "tenor": {
     "seat": "witness",
     "x": [
      "normal",
      "proud",
      "sweat",
      "shock"
     ]
    },
    "stagemanager": {
     "seat": "witness",
     "x": [
      "normal",
      "stressed",
      "laugh",
      "angry"
     ]
    },
    "prompter": {
     "seat": "witness",
     "x": [
      "normal",
      "smug",
      "sweat",
      "breakdown"
     ]
    },
    "director": {
     "seat": "witness",
     "x": [
      "normal",
      "shush",
      "angry",
      "sad"
     ]
    },
    "prosecutor": {
     "seat": "prosecution",
     "x": [
      "normal",
      "dramatic",
      "sweat",
      "faint"
     ]
    },
    "judge": {
     "seat": "judge",
     "x": [
      "normal",
      "surprised",
      "stern",
      "sleepy"
     ]
    },
    "maestro": {}
   },
   "evidence": {
    "report": {
     "icon": "ev_report"
    },
    "sheet": {
     "icon": "ev_sheet"
    },
    "selfie": {
     "icon": "ev_selfie"
    },
    "intercom": {
     "icon": "ev_intercom"
    },
    "trapdoor": {
     "icon": "ev_trapdoor"
    },
    "button": {
     "icon": "ev_button"
    },
    "letter": {
     "icon": "ev_letter"
    },
    "promptbook": {
     "icon": "ev_promptbook"
    }
   },
   "locations": {
    "visit": {
     "bg": "bg_visit",
     "idle": "idle_visit",
     "people": [
      {
       "who": "singer",
       "x": "normal",
       "idle": "idle_visit_singer",
       "topics": [
        {
         "id": "evening",
         "script": "t_visit_evening"
        },
        {
         "id": "role",
         "script": "t_visit_role"
        },
        {
         "id": "sheet",
         "script": "t_visit_sheet",
         "if": {
          "has": "sheet"
         }
        },
        {
         "id": "prompter",
         "script": "t_visit_prompter",
         "if": {
          "flag": "seen_promptbox"
         }
        }
       ],
       "present": {
        "sheet": "p_singer_sheet",
        "selfie": "p_singer_selfie"
       },
       "presentDefault": "p_singer_default"
      }
     ],
     "hotspots": [
      {
       "id": "glass",
       "spot": "glass",
       "script": "x_visit_glass"
      },
      {
       "id": "guard_chair",
       "spot": "guard_chair",
       "script": "x_visit_guard_chair"
      },
      {
       "id": "clock",
       "spot": "clock",
       "script": "x_visit_clock"
      }
     ]
    },
    "dressing": {
     "bg": "bg_dressing",
     "idle": "idle_dressing",
     "enter": "e_dressing",
     "hotspots": [
      {
       "id": "chair",
       "spot": "chair",
       "script": "x_dressing_chair"
      },
      {
       "id": "desk",
       "spot": "desk",
       "script": "x_dressing_desk"
      },
      {
       "id": "rug",
       "spot": "rug",
       "script": "x_dressing_rug"
      },
      {
       "id": "case",
       "spot": "case",
       "script": "x_dressing_case"
      },
      {
       "id": "mirror",
       "spot": "mirror",
       "script": "x_dressing_mirror"
      },
      {
       "id": "metronome",
       "spot": "metronome",
       "script": "x_dressing_metronome"
      }
     ]
    },
    "backstage": {
     "bg": "bg_backstage",
     "idle": "idle_backstage",
     "enter": "e_backstage",
     "people": [
      {
       "who": "stagemanager",
       "x": "normal",
       "idle": "idle_backstage_stagemanager",
       "topics": [
        {
         "id": "interval",
         "script": "t_backstage_interval"
        },
        {
         "id": "selfie",
         "script": "t_backstage_selfie"
        },
        {
         "id": "maestro",
         "script": "t_backstage_maestro"
        }
       ],
       "present": {
        "sheet": "p_stagemanager_sheet"
       },
       "presentDefault": "p_stagemanager_default"
      },
      {
       "who": "tenor",
       "x": "normal",
       "idle": "idle_backstage_tenor",
       "topics": [
        {
         "id": "corridor",
         "script": "t_backstage_corridor"
        },
        {
         "id": "voice",
         "script": "t_backstage_voice"
        },
        {
         "id": "understudy",
         "script": "t_backstage_understudy"
        }
       ],
       "present": {
        "selfie": "p_tenor_selfie"
       },
       "presentDefault": "p_tenor_default"
      }
     ],
     "hotspots": [
      {
       "id": "intercom",
       "spot": "intercom",
       "script": "x_backstage_intercom"
      },
      {
       "id": "ropes",
       "spot": "ropes",
       "script": "x_backstage_ropes"
      },
      {
       "id": "thunder",
       "spot": "thunder",
       "script": "x_backstage_thunder"
      },
      {
       "id": "rack",
       "spot": "rack",
       "script": "x_backstage_rack"
      }
     ]
    },
    "understage": {
     "bg": "bg_understage",
     "idle": "idle_understage",
     "enter": "e_understage",
     "hotspots": [
      {
       "id": "ladder",
       "spot": "ladder",
       "script": "x_understage_ladder"
      },
      {
       "id": "tunnel",
       "spot": "tunnel",
       "script": "x_understage_tunnel"
      },
      {
       "id": "props",
       "spot": "props",
       "script": "x_understage_props"
      },
      {
       "id": "footprints",
       "spot": "footprints",
       "script": "x_understage_footprints"
      }
     ]
    },
    "promptbox": {
     "bg": "bg_promptbox",
     "idle": "idle_promptbox",
     "enter": "e_promptbox",
     "people": [
      {
       "who": "prompter",
       "x": "normal",
       "idle": "idle_promptbox_prompter",
       "topics": [
        {
         "id": "interval",
         "script": "t_promptbox_interval"
        },
        {
         "id": "maestro",
         "script": "t_promptbox_maestro"
        },
        {
         "id": "button",
         "script": "t_promptbox_button",
         "if": {
          "has": "button"
         }
        },
        {
         "id": "suggeritron",
         "script": "t_promptbox_suggeritron",
         "if": {
          "has": "letter"
         }
        }
       ],
       "present": {
        "button": "p_prompter_button",
        "letter": "p_prompter_letter"
       },
       "presentDefault": "p_prompter_default"
      }
     ],
     "hotspots": [
      {
       "id": "book",
       "spot": "book",
       "script": "x_promptbox_book"
      },
      {
       "id": "thermos",
       "spot": "thermos",
       "script": "x_promptbox_thermos"
      },
      {
       "id": "lamp",
       "spot": "lamp",
       "script": "x_promptbox_lamp"
      }
     ]
    }
   },
   "moves": [
    "visit",
    "dressing",
    "backstage",
    "understage",
    "promptbox"
   ],
   "exit": {
    "if": {
     "all": [
      {
       "has": "sheet"
      },
      {
       "has": "selfie"
      },
      {
       "has": "intercom"
      },
      {
       "has": "trapdoor"
      },
      {
       "has": "button"
      },
      {
       "has": "letter"
      },
      {
       "has": "promptbook"
      }
     ]
    },
    "label": "go_court",
    "script": "trial_start",
    "hint": "exit_hint"
   },
   "ces": {
    "ce1": {
     "title": "ce1",
     "witness": "tenor",
     "loop": "ce1_loop",
     "wrong": "ce1_wrong",
     "statements": [
      {
       "id": "s1",
       "t": "ce1_s1",
       "x": "proud",
       "press": "ce1_p1"
      },
      {
       "id": "s2",
       "t": "ce1_s2",
       "x": "normal",
       "press": "ce1_p2"
      },
      {
       "id": "s3",
       "t": "ce1_s3",
       "x": "proud",
       "press": "ce1_p3"
      },
      {
       "id": "s4",
       "t": "ce1_s4",
       "x": "normal",
       "press": "ce1_p4",
       "solve": {
        "ev": "selfie",
        "script": "ce1_win"
       }
      }
     ]
    },
    "ce2": {
     "title": "ce2",
     "witness": "prompter",
     "loop": "ce2_loop",
     "wrong": "ce2_wrong",
     "statements": [
      {
       "id": "s1",
       "t": "ce2_s1",
       "x": "smug",
       "press": "ce2_p1"
      },
      {
       "id": "s2",
       "t": "ce2_s2",
       "x": "normal",
       "press": "ce2_p2",
       "solve": {
        "ev": "button",
        "script": "ce2_win"
       }
      },
      {
       "id": "s3",
       "t": "ce2_s3",
       "x": "smug",
       "press": "ce2_p3",
       "soft": [
        {
         "ev": "trapdoor",
         "script": "ce2_hint"
        }
       ]
      },
      {
       "id": "s4",
       "t": "ce2_s4",
       "x": "normal",
       "press": "ce2_p4"
      }
     ]
    },
    "ce3": {
     "title": "ce3",
     "witness": "prompter",
     "loop": "ce3_loop",
     "wrong": "ce3_wrong",
     "statements": [
      {
       "id": "s1",
       "t": "ce3_s1",
       "x": "sweat",
       "press": "ce3_p1"
      },
      {
       "id": "s2",
       "t": "ce3_s2",
       "x": "normal",
       "press": "ce3_p2",
       "if": {
        "not": {
         "flag": "ce3_box"
        }
       },
       "solve": {
        "ev": "selfie",
        "script": "ce3_box"
       }
      },
      {
       "id": "s2b",
       "t": "ce3_s2b",
       "x": "smug",
       "press": "ce3_p2b",
       "if": {
        "flag": "ce3_box"
       }
      },
      {
       "id": "s3",
       "t": "ce3_s3",
       "x": "normal",
       "press": "ce3_p3",
       "if": {
        "flag": "ce3_box"
       },
       "solve": {
        "ev": "letter",
        "script": "ce3_win"
       }
      },
      {
       "id": "s4",
       "t": "ce3_s4",
       "x": "sweat",
       "press": "ce3_p4"
      }
     ]
    }
   },
   "demands": {
    "d1": {
     "prompt": "d1",
     "answer": [
      "intercom"
     ],
     "script": "d1_win",
     "wrong": "d1_wrong"
    },
    "d2": {
     "prompt": "d2",
     "answer": [
      "trapdoor"
     ],
     "script": "d2_win",
     "wrong": "d2_wrong"
    },
    "d3": {
     "prompt": "d3",
     "answer": [
      "promptbook"
     ],
     "script": "d3_win",
     "wrong": "d3_wrong"
    }
   },
   "start": "prologue",
   "wrong": "wrong_default",
   "gameover": "gameover",
   "scripts": {
    "prologue": [
     {
      "bg": "bg_visit"
     },
     {
      "say": null,
      "t": "pro_1"
     },
     {
      "say": "student",
      "t": "pro_2",
      "x": "happy"
     },
     {
      "say": "ace",
      "t": "pro_3",
      "think": true
     },
     {
      "say": "student",
      "t": "pro_4",
      "x": "normal"
     },
     {
      "say": "singer",
      "t": "pro_5",
      "x": "nervous"
     },
     {
      "say": "ace",
      "t": "pro_6",
      "x": "sweat"
     },
     {
      "say": "singer",
      "t": "pro_7",
      "x": "nervous"
     },
     {
      "say": "student",
      "t": "pro_8",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "pro_9",
      "think": true
     },
     {
      "say": "singer",
      "t": "pro_10",
      "x": "normal"
     },
     {
      "say": "singer",
      "t": "pro_11",
      "x": "nervous"
     },
     {
      "say": "student",
      "t": "pro_12",
      "x": "normal"
     },
     {
      "get": "report"
     },
     {
      "say": "ace",
      "t": "pro_13",
      "think": true
     },
     {
      "say": null,
      "t": "pro_14"
     },
     {
      "say": "prosecutor",
      "t": "pro_15",
      "x": "dramatic"
     },
     {
      "say": "ace",
      "t": "pro_16",
      "x": "sweat"
     },
     {
      "say": "student",
      "t": "pro_17",
      "x": "happy"
     },
     {
      "say": "ace",
      "t": "pro_18",
      "think": true
     },
     {
      "investigate": "visit"
     }
    ],
    "x_visit_glass": [
     {
      "say": null,
      "t": "x_visit_glass_1"
     },
     {
      "say": "singer",
      "t": "x_visit_glass_2",
      "x": "happy"
     },
     {
      "say": "ace",
      "t": "x_visit_glass_3",
      "think": true
     }
    ],
    "x_visit_guard_chair": [
     {
      "say": null,
      "t": "x_visit_guard_chair_1"
     },
     {
      "say": "ace",
      "t": "x_visit_guard_chair_2",
      "think": true
     }
    ],
    "x_visit_clock": [
     {
      "say": null,
      "t": "x_visit_clock_1"
     },
     {
      "say": "ace",
      "t": "x_visit_clock_2",
      "x": "sweat",
      "think": true
     }
    ],
    "t_visit_evening": [
     {
      "say": "ace",
      "t": "t_visit_evening_1"
     },
     {
      "say": "singer",
      "t": "t_visit_evening_2",
      "x": "normal"
     },
     {
      "say": "singer",
      "t": "t_visit_evening_3",
      "x": "nervous"
     },
     {
      "say": "singer",
      "t": "t_visit_evening_4",
      "x": "happy"
     },
     {
      "say": "ace",
      "t": "t_visit_evening_5",
      "think": true
     }
    ],
    "t_visit_role": [
     {
      "say": "ace",
      "t": "t_visit_role_1"
     },
     {
      "say": "singer",
      "t": "t_visit_role_2",
      "x": "normal"
     },
     {
      "say": "singer",
      "t": "t_visit_role_3",
      "x": "sing"
     },
     {
      "say": "student",
      "t": "t_visit_role_4",
      "x": "cry"
     }
    ],
    "t_visit_sheet": [
     {
      "say": "ace",
      "t": "t_visit_sheet_1"
     },
     {
      "say": "singer",
      "t": "t_visit_sheet_2",
      "x": "nervous"
     },
     {
      "say": "ace",
      "t": "t_visit_sheet_3",
      "think": true
     }
    ],
    "t_visit_prompter": [
     {
      "say": "ace",
      "t": "t_visit_prompter_1"
     },
     {
      "say": "singer",
      "t": "t_visit_prompter_2",
      "x": "normal"
     },
     {
      "say": "singer",
      "t": "t_visit_prompter_3",
      "x": "happy"
     }
    ],
    "p_singer_sheet": [
     {
      "say": "singer",
      "t": "p_singer_sheet_1",
      "x": "nervous"
     }
    ],
    "p_singer_selfie": [
     {
      "say": "singer",
      "t": "p_singer_selfie_1",
      "x": "happy"
     },
     {
      "say": "ace",
      "t": "p_singer_selfie_2",
      "think": true
     }
    ],
    "p_singer_default": [
     {
      "say": "singer",
      "t": "p_singer_default_1",
      "x": "sing"
     }
    ],
    "e_dressing": [
     {
      "say": null,
      "t": "e_dressing_1"
     },
     {
      "say": "student",
      "t": "e_dressing_2",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "e_dressing_3",
      "think": true
     }
    ],
    "x_dressing_chair": [
     {
      "goto": "x_dressing_chair_again",
      "if": {
       "has": "sheet"
      }
     },
     {
      "say": null,
      "t": "x_dressing_chair_1"
     },
     {
      "get": "sheet"
     },
     {
      "say": "ace",
      "t": "x_dressing_chair_2",
      "think": true
     }
    ],
    "x_dressing_chair_again": [
     {
      "say": "ace",
      "t": "x_dressing_chair_again_1",
      "think": true
     }
    ],
    "x_dressing_desk": [
     {
      "goto": "x_dressing_desk_again",
      "if": {
       "has": "letter"
      }
     },
     {
      "say": null,
      "t": "x_dressing_desk_1"
     },
     {
      "say": null,
      "t": "x_dressing_desk_2"
     },
     {
      "get": "letter"
     },
     {
      "say": "ace",
      "t": "x_dressing_desk_3",
      "think": true
     }
    ],
    "x_dressing_desk_again": [
     {
      "say": "ace",
      "t": "x_dressing_desk_again_1",
      "think": true
     }
    ],
    "x_dressing_rug": [
     {
      "goto": "x_dressing_rug_again",
      "if": {
       "has": "trapdoor"
      }
     },
     {
      "say": null,
      "t": "x_dressing_rug_1"
     },
     {
      "say": "ace",
      "t": "x_dressing_rug_2",
      "x": "sweat"
     },
     {
      "say": null,
      "t": "x_dressing_rug_3"
     },
     {
      "get": "trapdoor"
     },
     {
      "set": "seen_trapdoor"
     },
     {
      "say": "student",
      "t": "x_dressing_rug_4",
      "x": "blush"
     }
    ],
    "x_dressing_rug_again": [
     {
      "say": "ace",
      "t": "x_dressing_rug_again_1",
      "think": true
     }
    ],
    "x_dressing_case": [
     {
      "say": null,
      "t": "x_dressing_case_1"
     },
     {
      "say": "ace",
      "t": "x_dressing_case_2",
      "think": true
     },
     {
      "say": "student",
      "t": "x_dressing_case_3",
      "x": "normal"
     }
    ],
    "x_dressing_mirror": [
     {
      "say": null,
      "t": "x_dressing_mirror_1"
     },
     {
      "say": "ace",
      "t": "x_dressing_mirror_2",
      "x": "confident"
     },
     {
      "say": "student",
      "t": "x_dressing_mirror_3",
      "x": "normal"
     }
    ],
    "x_dressing_metronome": [
     {
      "say": null,
      "t": "x_dressing_metronome_1"
     },
     {
      "say": "ace",
      "t": "x_dressing_metronome_2",
      "think": true
     }
    ],
    "e_backstage": [
     {
      "say": null,
      "t": "e_backstage_1"
     },
     {
      "say": "stagemanager",
      "t": "e_backstage_2",
      "x": "stressed"
     },
     {
      "say": "tenor",
      "t": "e_backstage_3",
      "x": "proud"
     },
     {
      "say": "student",
      "t": "e_backstage_4",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "e_backstage_5",
      "think": true
     }
    ],
    "x_backstage_intercom": [
     {
      "goto": "x_backstage_intercom_again",
      "if": {
       "has": "intercom"
      }
     },
     {
      "say": null,
      "t": "x_backstage_intercom_1"
     },
     {
      "say": null,
      "t": "x_backstage_intercom_2"
     },
     {
      "get": "intercom"
     },
     {
      "say": "ace",
      "t": "x_backstage_intercom_3",
      "think": true
     }
    ],
    "x_backstage_intercom_again": [
     {
      "say": "ace",
      "t": "x_backstage_intercom_again_1",
      "think": true
     }
    ],
    "x_backstage_ropes": [
     {
      "say": null,
      "t": "x_backstage_ropes_1"
     },
     {
      "say": "stagemanager",
      "t": "x_backstage_ropes_2",
      "x": "angry"
     }
    ],
    "x_backstage_thunder": [
     {
      "say": null,
      "t": "x_backstage_thunder_1"
     },
     {
      "say": "student",
      "t": "x_backstage_thunder_2",
      "x": "blush"
     }
    ],
    "x_backstage_rack": [
     {
      "say": null,
      "t": "x_backstage_rack_1"
     },
     {
      "say": "student",
      "t": "x_backstage_rack_2",
      "x": "happy"
     },
     {
      "say": "ace",
      "t": "x_backstage_rack_3",
      "think": true
     }
    ],
    "t_backstage_interval": [
     {
      "say": "ace",
      "t": "t_backstage_interval_1"
     },
     {
      "say": "stagemanager",
      "t": "t_backstage_interval_2",
      "x": "normal"
     },
     {
      "say": "stagemanager",
      "t": "t_backstage_interval_3",
      "x": "stressed"
     },
     {
      "say": "stagemanager",
      "t": "t_backstage_interval_4",
      "x": "angry"
     }
    ],
    "t_backstage_selfie": [
     {
      "goto": "t_backstage_selfie_again",
      "if": {
       "has": "selfie"
      }
     },
     {
      "say": "ace",
      "t": "t_backstage_selfie_1"
     },
     {
      "say": "stagemanager",
      "t": "t_backstage_selfie_2",
      "x": "laugh"
     },
     {
      "say": "stagemanager",
      "t": "t_backstage_selfie_3",
      "x": "normal"
     },
     {
      "get": "selfie"
     },
     {
      "say": "ace",
      "t": "t_backstage_selfie_4",
      "think": true
     }
    ],
    "t_backstage_selfie_again": [
     {
      "say": "stagemanager",
      "t": "t_backstage_selfie_again_1",
      "x": "normal"
     }
    ],
    "t_backstage_maestro": [
     {
      "say": "ace",
      "t": "t_backstage_maestro_1"
     },
     {
      "say": "stagemanager",
      "t": "t_backstage_maestro_2",
      "x": "stressed"
     },
     {
      "say": "stagemanager",
      "t": "t_backstage_maestro_3",
      "x": "laugh"
     }
    ],
    "t_backstage_corridor": [
     {
      "say": "ace",
      "t": "t_backstage_corridor_1"
     },
     {
      "say": "tenor",
      "t": "t_backstage_corridor_2",
      "x": "proud"
     },
     {
      "say": "tenor",
      "t": "t_backstage_corridor_3",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "t_backstage_corridor_4",
      "think": true
     }
    ],
    "t_backstage_voice": [
     {
      "say": "ace",
      "t": "t_backstage_voice_1"
     },
     {
      "say": "tenor",
      "t": "t_backstage_voice_2",
      "x": "proud"
     },
     {
      "say": "tenor",
      "t": "t_backstage_voice_3",
      "x": "normal"
     },
     {
      "say": "student",
      "t": "t_backstage_voice_4",
      "x": "cry"
     }
    ],
    "t_backstage_understudy": [
     {
      "say": "ace",
      "t": "t_backstage_understudy_1"
     },
     {
      "say": "tenor",
      "t": "t_backstage_understudy_2",
      "x": "normal"
     },
     {
      "say": "tenor",
      "t": "t_backstage_understudy_3",
      "x": "proud"
     },
     {
      "say": "ace",
      "t": "t_backstage_understudy_4",
      "think": true
     }
    ],
    "p_stagemanager_sheet": [
     {
      "say": "stagemanager",
      "t": "p_stagemanager_sheet_1",
      "x": "laugh"
     }
    ],
    "p_stagemanager_default": [
     {
      "say": "stagemanager",
      "t": "p_stagemanager_default_1",
      "x": "stressed"
     }
    ],
    "p_tenor_selfie": [
     {
      "say": "tenor",
      "t": "p_tenor_selfie_1",
      "x": "shock"
     },
     {
      "say": "tenor",
      "t": "p_tenor_selfie_2",
      "x": "normal"
     }
    ],
    "p_tenor_default": [
     {
      "say": "tenor",
      "t": "p_tenor_default_1",
      "x": "proud"
     }
    ],
    "e_understage": [
     {
      "say": null,
      "t": "e_understage_1"
     },
     {
      "say": "student",
      "t": "e_understage_2",
      "x": "cry"
     }
    ],
    "x_understage_ladder": [
     {
      "goto": "x_understage_ladder_again",
      "if": {
       "has": "button"
      }
     },
     {
      "say": null,
      "t": "x_understage_ladder_1"
     },
     {
      "say": null,
      "t": "x_understage_ladder_2"
     },
     {
      "get": "button"
     },
     {
      "say": "ace",
      "t": "x_understage_ladder_3",
      "think": true
     }
    ],
    "x_understage_ladder_again": [
     {
      "say": "ace",
      "t": "x_understage_ladder_again_1",
      "think": true
     }
    ],
    "x_understage_tunnel": [
     {
      "say": null,
      "t": "x_understage_tunnel_1"
     },
     {
      "set": "seen_tunnel"
     },
     {
      "say": "ace",
      "t": "x_understage_tunnel_2",
      "think": true
     }
    ],
    "x_understage_props": [
     {
      "say": null,
      "t": "x_understage_props_1"
     },
     {
      "say": "student",
      "t": "x_understage_props_2",
      "x": "cry"
     }
    ],
    "x_understage_footprints": [
     {
      "say": null,
      "t": "x_understage_footprints_1"
     },
     {
      "say": "ace",
      "t": "x_understage_footprints_2",
      "think": true
     }
    ],
    "e_promptbox": [
     {
      "set": "seen_promptbox"
     },
     {
      "say": null,
      "t": "e_promptbox_1"
     },
     {
      "say": "prompter",
      "t": "e_promptbox_2",
      "x": "smug"
     },
     {
      "say": "ace",
      "t": "e_promptbox_3",
      "x": "normal"
     },
     {
      "say": "prompter",
      "t": "e_promptbox_4",
      "x": "normal"
     },
     {
      "say": "student",
      "t": "e_promptbox_5",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "e_promptbox_6",
      "think": true
     }
    ],
    "x_promptbox_book": [
     {
      "goto": "x_promptbox_book_again",
      "if": {
       "has": "promptbook"
      }
     },
     {
      "say": "prompter",
      "t": "x_promptbox_book_1",
      "x": "smug"
     },
     {
      "say": null,
      "t": "x_promptbox_book_2"
     },
     {
      "get": "promptbook"
     },
     {
      "say": "prompter",
      "t": "x_promptbox_book_3",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "x_promptbox_book_4",
      "think": true
     }
    ],
    "x_promptbox_book_again": [
     {
      "say": "prompter",
      "t": "x_promptbox_book_again_1",
      "x": "smug"
     }
    ],
    "x_promptbox_thermos": [
     {
      "say": "prompter",
      "t": "x_promptbox_thermos_1",
      "x": "sweat"
     },
     {
      "say": null,
      "t": "x_promptbox_thermos_2"
     },
     {
      "set": "seen_thermos"
     },
     {
      "say": "ace",
      "t": "x_promptbox_thermos_3",
      "think": true
     }
    ],
    "x_promptbox_lamp": [
     {
      "say": null,
      "t": "x_promptbox_lamp_1"
     },
     {
      "say": "prompter",
      "t": "x_promptbox_lamp_2",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "x_promptbox_lamp_3",
      "think": true
     }
    ],
    "t_promptbox_interval": [
     {
      "say": "ace",
      "t": "t_promptbox_interval_1"
     },
     {
      "say": "prompter",
      "t": "t_promptbox_interval_2",
      "x": "smug"
     },
     {
      "say": "prompter",
      "t": "t_promptbox_interval_3",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "t_promptbox_interval_4",
      "think": true
     }
    ],
    "t_promptbox_maestro": [
     {
      "say": "ace",
      "t": "t_promptbox_maestro_1"
     },
     {
      "say": "prompter",
      "t": "t_promptbox_maestro_2",
      "x": "normal"
     },
     {
      "say": "prompter",
      "t": "t_promptbox_maestro_3",
      "x": "smug"
     }
    ],
    "t_promptbox_button": [
     {
      "say": "ace",
      "t": "t_promptbox_button_1"
     },
     {
      "say": "prompter",
      "t": "t_promptbox_button_2",
      "x": "sweat"
     },
     {
      "say": "ace",
      "t": "t_promptbox_button_3",
      "think": true
     }
    ],
    "t_promptbox_suggeritron": [
     {
      "say": "ace",
      "t": "t_promptbox_suggeritron_1"
     },
     {
      "say": null,
      "t": "t_promptbox_suggeritron_2"
     },
     {
      "say": "prompter",
      "t": "t_promptbox_suggeritron_3",
      "x": "sweat"
     },
     {
      "say": "ace",
      "t": "t_promptbox_suggeritron_4",
      "think": true
     }
    ],
    "p_prompter_button": [
     {
      "say": "prompter",
      "t": "p_prompter_button_1",
      "x": "sweat"
     }
    ],
    "p_prompter_letter": [
     {
      "say": "prompter",
      "t": "p_prompter_letter_1",
      "x": "sweat"
     },
     {
      "say": "ace",
      "t": "p_prompter_letter_2",
      "think": true
     }
    ],
    "p_prompter_default": [
     {
      "say": "prompter",
      "t": "p_prompter_default_1",
      "x": "smug"
     }
    ],
    "exit_hint": [
     {
      "say": "student",
      "t": "exit_hint_1",
      "x": "happy"
     },
     {
      "say": "ace",
      "t": "exit_hint_2",
      "think": true
     }
    ],
    "trial_start": [
     {
      "bg": "court_judge"
     },
     {
      "court": true
     },
     {
      "show": null
     },
     {
      "say": null,
      "t": "trial_1"
     },
     {
      "say": "judge",
      "t": "trial_2",
      "x": "normal"
     },
     {
      "say": "judge",
      "t": "trial_3",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "trial_4",
      "x": "normal"
     },
     {
      "say": "student",
      "t": "trial_5",
      "x": "blush"
     },
     {
      "say": "ace",
      "t": "trial_6",
      "x": "sweat",
      "think": true
     },
     {
      "say": "prosecutor",
      "t": "trial_7",
      "x": "dramatic"
     },
     {
      "say": "judge",
      "t": "trial_8",
      "x": "surprised"
     },
     {
      "say": "prosecutor",
      "t": "trial_9",
      "x": "normal"
     },
     {
      "say": "tenor",
      "t": "trial_10",
      "x": "proud"
     },
     {
      "say": "judge",
      "t": "trial_11",
      "x": "normal"
     },
     {
      "ce": "ce1"
     }
    ],
    "ce1_p1": [
     {
      "say": "ace",
      "t": "ce1_p1_1"
     },
     {
      "say": "tenor",
      "t": "ce1_p1_2",
      "x": "proud"
     },
     {
      "say": "judge",
      "t": "ce1_p1_3",
      "x": "surprised"
     }
    ],
    "ce1_p2": [
     {
      "say": "ace",
      "t": "ce1_p2_1"
     },
     {
      "say": "tenor",
      "t": "ce1_p2_2",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "ce1_p2_3",
      "think": true
     }
    ],
    "ce1_p3": [
     {
      "say": "ace",
      "t": "ce1_p3_1",
      "x": "point"
     },
     {
      "say": "tenor",
      "t": "ce1_p3_2",
      "x": "proud"
     },
     {
      "still": "st_protest",
      "shout": "protest"
     },
     {
      "say": "prosecutor",
      "t": "ce1_p3_3",
      "x": "dramatic"
     },
     {
      "say": "judge",
      "t": "ce1_p3_4",
      "x": "normal"
     }
    ],
    "ce1_p4": [
     {
      "say": "ace",
      "t": "ce1_p4_1"
     },
     {
      "say": "tenor",
      "t": "ce1_p4_2",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "ce1_p4_3",
      "think": true
     }
    ],
    "ce1_loop": [
     {
      "say": "judge",
      "t": "ce1_loop_1",
      "x": "sleepy"
     }
    ],
    "ce1_wrong": [
     {
      "say": null,
      "t": "ce1_wrong_1"
     },
     {
      "say": "judge",
      "t": "ce1_wrong_2",
      "x": "stern"
     }
    ],
    "ce1_win": [
     {
      "still": "st_ace",
      "shout": "ace"
     },
     {
      "say": "ace",
      "t": "ce1_win_1",
      "x": "point"
     },
     {
      "say": "ace",
      "t": "ce1_win_2",
      "x": "confident"
     },
     {
      "say": "tenor",
      "t": "ce1_win_3",
      "x": "shock"
     },
     {
      "say": "prosecutor",
      "t": "ce1_win_4",
      "x": "dramatic"
     },
     {
      "say": "singer",
      "t": "ce1_win_5",
      "x": "nervous"
     },
     {
      "say": "judge",
      "t": "ce1_win_6",
      "x": "normal"
     },
     {
      "demand": "d1"
     }
    ],
    "d1_wrong": [
     {
      "say": "prosecutor",
      "t": "d1_wrong_1",
      "x": "dramatic"
     },
     {
      "say": "judge",
      "t": "d1_wrong_2",
      "x": "stern"
     }
    ],
    "d1_win": [
     {
      "still": "st_ace",
      "shout": "ace"
     },
     {
      "say": "ace",
      "t": "d1_win_1",
      "x": "point"
     },
     {
      "say": "ace",
      "t": "d1_win_2",
      "x": "confident"
     },
     {
      "say": "prosecutor",
      "t": "d1_win_3",
      "x": "sweat"
     },
     {
      "say": "tenor",
      "t": "d1_win_4",
      "x": "proud"
     },
     {
      "say": "ace",
      "t": "d1_win_5",
      "x": "point"
     },
     {
      "say": "judge",
      "t": "d1_win_6",
      "x": "surprised"
     },
     {
      "say": "judge",
      "t": "d1_win_7",
      "x": "normal"
     },
     {
      "demand": "d2"
     }
    ],
    "d2_wrong": [
     {
      "say": "tenor",
      "t": "d2_wrong_1",
      "x": "proud"
     },
     {
      "say": "judge",
      "t": "d2_wrong_2",
      "x": "stern"
     }
    ],
    "d2_win": [
     {
      "still": "st_ace",
      "shout": "ace"
     },
     {
      "say": "ace",
      "t": "d2_win_1",
      "x": "point"
     },
     {
      "say": "ace",
      "t": "d2_win_2",
      "x": "confident"
     },
     {
      "say": "judge",
      "t": "d2_win_3",
      "x": "surprised"
     },
     {
      "say": "prosecutor",
      "t": "d2_win_4",
      "x": "sweat"
     },
     {
      "say": "prompter",
      "t": "d2_win_5",
      "x": "smug"
     },
     {
      "say": "judge",
      "t": "d2_win_6",
      "x": "stern"
     },
     {
      "ce": "ce2"
     }
    ],
    "ce2_p1": [
     {
      "say": "ace",
      "t": "ce2_p1_1"
     },
     {
      "say": "prompter",
      "t": "ce2_p1_2",
      "x": "smug"
     },
     {
      "say": "judge",
      "t": "ce2_p1_3",
      "x": "surprised"
     }
    ],
    "ce2_p2": [
     {
      "say": "ace",
      "t": "ce2_p2_1",
      "x": "point"
     },
     {
      "say": "prompter",
      "t": "ce2_p2_2",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "ce2_p2_3",
      "think": true
     }
    ],
    "ce2_p3": [
     {
      "say": "ace",
      "t": "ce2_p3_1"
     },
     {
      "say": "prompter",
      "t": "ce2_p3_2",
      "x": "smug"
     }
    ],
    "ce2_p4": [
     {
      "say": "ace",
      "t": "ce2_p4_1"
     },
     {
      "say": "prompter",
      "t": "ce2_p4_2",
      "x": "normal"
     }
    ],
    "ce2_loop": [
     {
      "say": "judge",
      "t": "ce2_loop_1",
      "x": "normal"
     }
    ],
    "ce2_wrong": [
     {
      "say": "prompter",
      "t": "ce2_wrong_1",
      "x": "smug"
     },
     {
      "say": "judge",
      "t": "ce2_wrong_2",
      "x": "stern"
     }
    ],
    "ce2_hint": [
     {
      "say": "ace",
      "t": "ce2_hint_1",
      "think": true
     }
    ],
    "ce2_win": [
     {
      "still": "st_ace",
      "shout": "ace"
     },
     {
      "say": "ace",
      "t": "ce2_win_1",
      "x": "point"
     },
     {
      "say": "ace",
      "t": "ce2_win_2",
      "x": "confident"
     },
     {
      "say": "prompter",
      "t": "ce2_win_3",
      "x": "sweat"
     },
     {
      "say": "prosecutor",
      "t": "ce2_win_4",
      "x": "sweat"
     },
     {
      "say": "prompter",
      "t": "ce2_win_5",
      "x": "sweat"
     },
     {
      "say": "judge",
      "t": "ce2_win_6",
      "x": "normal"
     },
     {
      "ce": "ce3"
     }
    ],
    "ce3_p1": [
     {
      "say": "ace",
      "t": "ce3_p1_1"
     },
     {
      "say": "prompter",
      "t": "ce3_p1_2",
      "x": "sweat"
     }
    ],
    "ce3_p2": [
     {
      "say": "ace",
      "t": "ce3_p2_1"
     },
     {
      "say": "prompter",
      "t": "ce3_p2_2",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "ce3_p2_3",
      "think": true
     }
    ],
    "ce3_p2b": [
     {
      "say": "ace",
      "t": "ce3_p2b_1",
      "x": "point"
     },
     {
      "say": "prompter",
      "t": "ce3_p2b_2",
      "x": "sweat"
     }
    ],
    "ce3_p3": [
     {
      "say": "ace",
      "t": "ce3_p3_1"
     },
     {
      "say": "prompter",
      "t": "ce3_p3_2",
      "x": "normal"
     }
    ],
    "ce3_p4": [
     {
      "say": "ace",
      "t": "ce3_p4_1"
     },
     {
      "say": "prompter",
      "t": "ce3_p4_2",
      "x": "sweat"
     }
    ],
    "ce3_loop": [
     {
      "say": "judge",
      "t": "ce3_loop_1",
      "x": "normal"
     }
    ],
    "ce3_wrong": [
     {
      "say": null,
      "t": "ce3_wrong_1"
     },
     {
      "say": "judge",
      "t": "ce3_wrong_2",
      "x": "stern"
     }
    ],
    "ce3_box": [
     {
      "still": "st_ace",
      "shout": "ace"
     },
     {
      "say": "ace",
      "t": "ce3_box_1",
      "x": "point"
     },
     {
      "say": "prompter",
      "t": "ce3_box_2",
      "x": "sweat"
     },
     {
      "say": "judge",
      "t": "ce3_box_3",
      "x": "normal"
     },
     {
      "set": "ce3_box"
     },
     {
      "ce": "ce3"
     }
    ],
    "ce3_win": [
     {
      "still": "st_ace",
      "shout": "ace"
     },
     {
      "say": "ace",
      "t": "ce3_win_1",
      "x": "point"
     },
     {
      "say": "ace",
      "t": "ce3_win_2",
      "x": "confident"
     },
     {
      "say": "prompter",
      "t": "ce3_win_3",
      "x": "breakdown"
     },
     {
      "say": "prosecutor",
      "t": "ce3_win_4",
      "x": "sweat"
     },
     {
      "say": "judge",
      "t": "ce3_win_5",
      "x": "normal"
     },
     {
      "demand": "d3"
     }
    ],
    "d3_wrong": [
     {
      "say": "prompter",
      "t": "d3_wrong_1",
      "x": "smug"
     },
     {
      "say": "judge",
      "t": "d3_wrong_2",
      "x": "stern"
     }
    ],
    "d3_win": [
     {
      "still": "st_ace",
      "shout": "ace"
     },
     {
      "say": "ace",
      "t": "d3_win_1",
      "x": "point"
     },
     {
      "say": "ace",
      "t": "d3_win_2",
      "x": "confident"
     },
     {
      "say": "ace",
      "t": "d3_win_3",
      "think": true,
      "if": {
       "flag": "seen_thermos"
      }
     },
     {
      "say": "prompter",
      "t": "d3_win_4",
      "x": "breakdown"
     },
     {
      "say": null,
      "t": "d3_win_5"
     },
     {
      "say": null,
      "t": "d3_win_6"
     },
     {
      "say": "prompter",
      "t": "d3_win_7",
      "x": "breakdown"
     },
     {
      "say": "prosecutor",
      "t": "d3_win_8",
      "x": "faint"
     },
     {
      "say": "judge",
      "t": "d3_win_9",
      "x": "normal"
     },
     {
      "say": "judge",
      "t": "d3_win_10",
      "x": "normal"
     },
     {
      "still": "st_verdict",
      "shout": "notguilty"
     },
     {
      "say": "judge",
      "t": "d3_win_11",
      "x": "normal"
     },
     {
      "say": "tenor",
      "t": "d3_win_12",
      "x": "proud"
     },
     {
      "say": null,
      "t": "d3_win_13"
     },
     {
      "say": "director",
      "t": "d3_win_14",
      "x": "shush"
     },
     {
      "say": "tenor",
      "t": "d3_win_15",
      "x": "sweat"
     },
     {
      "court": false
     },
     {
      "bg": "bg_backstage"
     },
     {
      "show": null
     },
     {
      "say": null,
      "t": "d3_win_16"
     },
     {
      "say": null,
      "t": "d3_win_17"
     },
     {
      "say": "singer",
      "t": "d3_win_18",
      "x": "happy"
     },
     {
      "say": "student",
      "t": "d3_win_19",
      "x": "blush"
     },
     {
      "say": "ace",
      "t": "d3_win_20",
      "x": "confident"
     },
     {
      "say": "ace",
      "t": "d3_win_21",
      "think": true
     },
     {
      "end": "win"
     }
    ],
    "wrong_default": [
     {
      "say": "judge",
      "t": "wrong_default_1",
      "x": "stern"
     }
    ],
    "gameover": [
     {
      "say": "judge",
      "t": "gameover_1",
      "x": "stern"
     },
     {
      "still": "st_verdict",
      "shout": "guilty"
     }
    ]
   }
  }
 ]
});
