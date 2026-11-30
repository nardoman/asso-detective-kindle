ACEDET.addPack({
 "format": 1,
 "id": "core",
 "version": [
  1,
  1,
  0
 ],
 "cases": [
  {
   "id": "c1",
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
    "custodian": {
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
    "curator": {}
   },
   "evidence": {
    "autopsy": {
     "icon": "ev_autopsy"
    },
    "scarf": {
     "icon": "ev_scarf"
    },
    "list": {
     "icon": "ev_list"
    },
    "receipt": {
     "icon": "ev_receipt"
    },
    "blackout": {
     "icon": "ev_blackout"
    },
    "badgelog": {
     "icon": "ev_badgelog"
    },
    "text": {
     "icon": "ev_text"
    },
    "owl": {
     "icon": "ev_owl"
    }
   },
   "locations": {
    "visit": {
     "bg": "bg_visit",
     "idle": "idle_visit",
     "people": [
      {
       "who": "student",
       "x": "normal",
       "idle": "idle_visit_student",
       "topics": [
        {
         "id": "argument",
         "script": "t_visit_argument"
        },
        {
         "id": "scarf",
         "script": "t_visit_scarf"
        },
        {
         "id": "leaving",
         "script": "t_visit_leaving"
        },
        {
         "id": "custodian",
         "script": "t_visit_custodian",
         "if": {
          "flag": "seen_booth"
         }
        }
       ],
       "present": {
        "scarf": "p_student_scarf"
       },
       "presentDefault": "p_student_default"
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
    "manuscripts": {
     "bg": "bg_manuscripts",
     "idle": "idle_manuscripts",
     "enter": "e_manuscripts",
     "hotspots": [
      {
       "id": "chair",
       "spot": "chair",
       "script": "x_manuscripts_chair"
      },
      {
       "id": "drawer",
       "spot": "drawer",
       "script": "x_manuscripts_drawer"
      },
      {
       "id": "shelf_gap",
       "spot": "shelf_gap",
       "script": "x_manuscripts_shelf_gap"
      },
      {
       "id": "shelf_owl",
       "spot": "shelf_owl",
       "script": "x_manuscripts_shelf_owl"
      },
      {
       "id": "window",
       "spot": "window",
       "script": "x_manuscripts_window"
      },
      {
       "id": "outline",
       "spot": "outline",
       "script": "x_manuscripts_outline"
      }
     ]
    },
    "booth": {
     "bg": "bg_booth",
     "idle": "idle_booth",
     "enter": "e_booth",
     "people": [
      {
       "who": "custodian",
       "x": "smug",
       "idle": "idle_booth_custodian",
       "topics": [
        {
         "id": "that_night",
         "script": "t_booth_that_night"
        },
        {
         "id": "torch",
         "script": "t_booth_torch"
        },
        {
         "id": "return_box",
         "script": "t_booth_return_box",
         "if": {
          "flag": "box_seen"
         }
        }
       ],
       "present": {
        "owl": "p_custodian_owl",
        "scarf": "p_custodian_scarf"
       },
       "presentDefault": "p_custodian_default"
      }
     ],
     "hotspots": [
      {
       "id": "noticeboard",
       "spot": "noticeboard",
       "script": "x_booth_noticeboard"
      },
      {
       "id": "terminal",
       "spot": "terminal",
       "script": "x_booth_terminal"
      },
      {
       "id": "keys",
       "spot": "keys",
       "script": "x_booth_keys"
      },
      {
       "id": "torch",
       "spot": "torch",
       "script": "x_booth_torch"
      },
      {
       "id": "thermos",
       "spot": "thermos",
       "script": "x_booth_thermos"
      }
     ]
    },
    "entrance": {
     "bg": "bg_entrance",
     "idle": "idle_entrance",
     "enter": "e_entrance",
     "hotspots": [
      {
       "id": "return_box",
       "spot": "return_box",
       "script": "x_entrance_return_box"
      },
      {
       "id": "camera",
       "spot": "camera",
       "script": "x_entrance_camera"
      },
      {
       "id": "posters",
       "spot": "posters",
       "script": "x_entrance_posters"
      },
      {
       "id": "door",
       "spot": "door",
       "script": "x_entrance_door"
      }
     ]
    },
    "office": {
     "bg": "bg_office",
     "idle": "idle_office",
     "enter": "e_office",
     "people": [
      {
       "who": "director",
       "x": "normal",
       "idle": "idle_office_director",
       "topics": [
        {
         "id": "curator",
         "script": "t_office_curator"
        },
        {
         "id": "message",
         "script": "t_office_message"
        },
        {
         "id": "keys",
         "script": "t_office_keys",
         "if": {
          "flag": "box_seen"
         }
        }
       ],
       "present": {
        "owl": "p_director_owl"
       },
       "presentDefault": "p_director_default"
      }
     ],
     "hotspots": [
      {
       "id": "sign",
       "spot": "sign",
       "script": "x_office_sign"
      },
      {
       "id": "plant",
       "spot": "plant",
       "script": "x_office_plant"
      },
      {
       "id": "phone",
       "spot": "phone",
       "script": "x_office_phone"
      }
     ]
    }
   },
   "moves": [
    "visit",
    "manuscripts",
    "booth",
    "entrance",
    "office"
   ],
   "exit": {
    "if": {
     "all": [
      {
       "has": "scarf"
      },
      {
       "has": "list"
      },
      {
       "has": "receipt"
      },
      {
       "has": "blackout"
      },
      {
       "has": "badgelog"
      },
      {
       "has": "text"
      },
      {
       "has": "owl"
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
     "witness": "custodian",
     "loop": "ce1_loop",
     "wrong": "ce1_wrong",
     "statements": [
      {
       "id": "s1",
       "t": "ce1_s1",
       "x": "smug",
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
       "x": "smug",
       "press": "ce1_p3",
       "solve": {
        "ev": "blackout",
        "script": "ce1_win"
       }
      },
      {
       "id": "s4",
       "t": "ce1_s4",
       "x": "normal",
       "press": "ce1_p4"
      }
     ]
    },
    "ce2": {
     "title": "ce2",
     "witness": "custodian",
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
       "press": "ce2_p2"
      },
      {
       "id": "s3",
       "t": "ce2_s3",
       "x": "smug",
       "press": "ce2_p3",
       "solve": {
        "ev": "scarf",
        "script": "ce2_win"
       }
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
     "witness": "custodian",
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
       "soft": [
        {
         "ev": "badgelog",
         "script": "ce3_hint"
        }
       ]
      },
      {
       "id": "s2b",
       "t": "ce3_s2b",
       "x": "smug",
       "press": "ce3_p2b",
       "if": {
        "flag": "ce3_beep"
       },
       "solve": {
        "ev": "badgelog",
        "script": "ce3_win"
       }
      },
      {
       "id": "s3",
       "t": "ce3_s3",
       "x": "normal",
       "press": "ce3_p3"
      }
     ]
    },
    "ce4": {
     "title": "ce4",
     "witness": "custodian",
     "loop": "ce4_loop",
     "wrong": "ce4_wrong",
     "statements": [
      {
       "id": "s1",
       "t": "ce4_s1",
       "x": "normal",
       "press": "ce4_p1"
      },
      {
       "id": "s2",
       "t": "ce4_s2",
       "x": "sweat",
       "press": "ce4_p2"
      },
      {
       "id": "s3",
       "t": "ce4_s3",
       "x": "smug",
       "press": "ce4_p3",
       "solve": {
        "ev": "autopsy",
        "script": "ce4_win"
       }
      },
      {
       "id": "s4",
       "t": "ce4_s4",
       "x": "normal",
       "press": "ce4_p4"
      }
     ]
    }
   },
   "demands": {
    "d1": {
     "prompt": "d1",
     "answer": [
      "text"
     ],
     "script": "d1_win",
     "wrong": "d1_wrong"
    },
    "d2": {
     "prompt": "d2",
     "answer": [
      "owl"
     ],
     "script": "d2_win",
     "wrong": "d2_wrong"
    },
    "d3": {
     "prompt": "d3",
     "answer": [
      "list"
     ],
     "script": "d3_win",
     "wrong": "d3_wrong"
    },
    "d4": {
     "prompt": "d4",
     "answer": [
      "receipt"
     ],
     "script": "d4_win",
     "wrong": "d4_wrong"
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
      "x": "blush"
     },
     {
      "say": "ace",
      "t": "pro_3"
     },
     {
      "say": "ace",
      "t": "pro_4",
      "think": true
     },
     {
      "say": "ace",
      "t": "pro_5"
     },
     {
      "say": "student",
      "t": "pro_6",
      "x": "normal"
     },
     {
      "say": "student",
      "t": "pro_7",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "pro_8",
      "think": true
     },
     {
      "say": "student",
      "t": "pro_9",
      "x": "blush"
     },
     {
      "say": "ace",
      "t": "pro_10"
     },
     {
      "get": "autopsy"
     },
     {
      "say": "ace",
      "t": "pro_11",
      "think": true
     },
     {
      "say": "student",
      "t": "pro_12",
      "x": "cry"
     },
     {
      "say": "ace",
      "t": "pro_13"
     },
     {
      "say": "student",
      "t": "pro_14",
      "x": "blush"
     },
     {
      "say": "ace",
      "t": "pro_15",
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
      "say": "ace",
      "t": "x_visit_glass_2",
      "think": true
     },
     {
      "say": "student",
      "t": "x_visit_glass_3",
      "x": "blush"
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
      "think": true
     }
    ],
    "t_visit_argument": [
     {
      "say": "ace",
      "t": "t_visit_argument_1"
     },
     {
      "say": "student",
      "t": "t_visit_argument_2",
      "x": "blush"
     },
     {
      "say": "student",
      "t": "t_visit_argument_3",
      "x": "cry"
     },
     {
      "say": "ace",
      "t": "t_visit_argument_4"
     },
     {
      "say": "student",
      "t": "t_visit_argument_5",
      "x": "blush"
     },
     {
      "say": "ace",
      "t": "t_visit_argument_6",
      "think": true
     },
     {
      "say": "student",
      "t": "t_visit_argument_7",
      "x": "normal"
     }
    ],
    "t_visit_scarf": [
     {
      "say": "ace",
      "t": "t_visit_scarf_1"
     },
     {
      "say": "student",
      "t": "t_visit_scarf_2",
      "x": "cry"
     },
     {
      "say": "student",
      "t": "t_visit_scarf_3",
      "x": "blush"
     },
     {
      "say": "student",
      "t": "t_visit_scarf_4",
      "x": "cry"
     },
     {
      "say": "ace",
      "t": "t_visit_scarf_5",
      "think": true
     }
    ],
    "t_visit_leaving": [
     {
      "say": "ace",
      "t": "t_visit_leaving_1"
     },
     {
      "say": "student",
      "t": "t_visit_leaving_2",
      "x": "normal"
     },
     {
      "say": "student",
      "t": "t_visit_leaving_3",
      "x": "blush"
     },
     {
      "say": "ace",
      "t": "t_visit_leaving_4"
     },
     {
      "say": "student",
      "t": "t_visit_leaving_5",
      "x": "cry"
     },
     {
      "say": "ace",
      "t": "t_visit_leaving_6",
      "think": true
     }
    ],
    "t_visit_custodian": [
     {
      "say": "ace",
      "t": "t_visit_custodian_1"
     },
     {
      "say": "student",
      "t": "t_visit_custodian_2",
      "x": "normal"
     },
     {
      "say": "student",
      "t": "t_visit_custodian_3",
      "x": "blush"
     },
     {
      "say": "ace",
      "t": "t_visit_custodian_4",
      "think": true
     },
     {
      "say": "student",
      "t": "t_visit_custodian_5",
      "x": "normal"
     }
    ],
    "p_student_scarf": [
     {
      "say": "student",
      "t": "p_student_scarf_1",
      "x": "happy"
     },
     {
      "say": "student",
      "t": "p_student_scarf_2",
      "x": "blush"
     }
    ],
    "p_student_default": [
     {
      "say": "student",
      "t": "p_student_default_1",
      "x": "blush"
     }
    ],
    "e_manuscripts": [
     {
      "say": null,
      "t": "e_manuscripts_1"
     },
     {
      "say": "ace",
      "t": "e_manuscripts_2",
      "think": true
     }
    ],
    "x_manuscripts_chair": [
     {
      "goto": "x_manuscripts_chair_again",
      "if": {
       "has": "scarf"
      }
     },
     {
      "say": null,
      "t": "x_manuscripts_chair_1"
     },
     {
      "say": null,
      "t": "x_manuscripts_chair_2"
     },
     {
      "say": "ace",
      "t": "x_manuscripts_chair_3",
      "think": true
     },
     {
      "get": "scarf"
     }
    ],
    "x_manuscripts_chair_again": [
     {
      "say": "ace",
      "t": "x_manuscripts_chair_again_1",
      "think": true
     }
    ],
    "x_manuscripts_drawer": [
     {
      "goto": "x_manuscripts_drawer_again",
      "if": {
       "has": "receipt"
      }
     },
     {
      "say": null,
      "t": "x_manuscripts_drawer_1"
     },
     {
      "get": "list"
     },
     {
      "say": "ace",
      "t": "x_manuscripts_drawer_2",
      "think": true
     },
     {
      "say": null,
      "t": "x_manuscripts_drawer_3"
     },
     {
      "get": "receipt"
     },
     {
      "say": "ace",
      "t": "x_manuscripts_drawer_4"
     },
     {
      "say": "ace",
      "t": "x_manuscripts_drawer_5",
      "think": true
     }
    ],
    "x_manuscripts_drawer_again": [
     {
      "say": "ace",
      "t": "x_manuscripts_drawer_again_1",
      "think": true
     }
    ],
    "x_manuscripts_shelf_gap": [
     {
      "say": null,
      "t": "x_manuscripts_shelf_gap_1"
     },
     {
      "say": "ace",
      "t": "x_manuscripts_shelf_gap_2",
      "think": true
     }
    ],
    "x_manuscripts_shelf_owl": [
     {
      "say": null,
      "t": "x_manuscripts_shelf_owl_1"
     },
     {
      "say": "ace",
      "t": "x_manuscripts_shelf_owl_2",
      "think": true
     },
     {
      "set": "owl_twin"
     },
     {
      "say": "ace",
      "t": "x_manuscripts_shelf_owl_3",
      "think": true
     }
    ],
    "x_manuscripts_window": [
     {
      "say": null,
      "t": "x_manuscripts_window_1"
     },
     {
      "say": "ace",
      "t": "x_manuscripts_window_2",
      "think": true
     }
    ],
    "x_manuscripts_outline": [
     {
      "say": null,
      "t": "x_manuscripts_outline_1"
     },
     {
      "say": "ace",
      "t": "x_manuscripts_outline_2",
      "think": true
     }
    ],
    "e_booth": [
     {
      "set": "seen_booth"
     },
     {
      "say": null,
      "t": "e_booth_1"
     },
     {
      "say": "custodian",
      "t": "e_booth_2",
      "x": "smug"
     },
     {
      "say": "custodian",
      "t": "e_booth_3",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "e_booth_4"
     },
     {
      "say": "custodian",
      "t": "e_booth_5",
      "x": "smug"
     },
     {
      "say": "ace",
      "t": "e_booth_6",
      "think": true
     }
    ],
    "x_booth_noticeboard": [
     {
      "goto": "x_booth_noticeboard_again",
      "if": {
       "has": "blackout"
      }
     },
     {
      "say": null,
      "t": "x_booth_noticeboard_1"
     },
     {
      "get": "blackout"
     },
     {
      "say": "ace",
      "t": "x_booth_noticeboard_2",
      "think": true
     },
     {
      "say": "custodian",
      "t": "x_booth_noticeboard_3",
      "x": "smug"
     }
    ],
    "x_booth_noticeboard_again": [
     {
      "say": "ace",
      "t": "x_booth_noticeboard_again_1",
      "think": true
     }
    ],
    "x_booth_terminal": [
     {
      "goto": "x_booth_terminal_again",
      "if": {
       "has": "badgelog"
      }
     },
     {
      "say": "ace",
      "t": "x_booth_terminal_1"
     },
     {
      "say": "custodian",
      "t": "x_booth_terminal_2",
      "x": "smug"
     },
     {
      "say": null,
      "t": "x_booth_terminal_3"
     },
     {
      "get": "badgelog"
     },
     {
      "say": "ace",
      "t": "x_booth_terminal_4",
      "think": true
     }
    ],
    "x_booth_terminal_again": [
     {
      "say": "custodian",
      "t": "x_booth_terminal_again_1",
      "x": "smug"
     }
    ],
    "x_booth_keys": [
     {
      "say": null,
      "t": "x_booth_keys_1"
     },
     {
      "say": "custodian",
      "t": "x_booth_keys_2",
      "x": "sweat"
     }
    ],
    "x_booth_torch": [
     {
      "say": null,
      "t": "x_booth_torch_1"
     },
     {
      "say": "ace",
      "t": "x_booth_torch_2",
      "think": true
     }
    ],
    "x_booth_thermos": [
     {
      "say": null,
      "t": "x_booth_thermos_1"
     },
     {
      "say": "custodian",
      "t": "x_booth_thermos_2",
      "x": "normal"
     }
    ],
    "t_booth_that_night": [
     {
      "say": "ace",
      "t": "t_booth_that_night_1"
     },
     {
      "say": "custodian",
      "t": "t_booth_that_night_2",
      "x": "smug"
     },
     {
      "say": "custodian",
      "t": "t_booth_that_night_3",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "t_booth_that_night_4"
     },
     {
      "say": "custodian",
      "t": "t_booth_that_night_5",
      "x": "smug"
     },
     {
      "say": "custodian",
      "t": "t_booth_that_night_6",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "t_booth_that_night_7",
      "think": true
     }
    ],
    "t_booth_torch": [
     {
      "say": "ace",
      "t": "t_booth_torch_1"
     },
     {
      "say": "custodian",
      "t": "t_booth_torch_2",
      "x": "smug"
     },
     {
      "say": "custodian",
      "t": "t_booth_torch_3",
      "x": "normal"
     },
     {
      "say": "custodian",
      "t": "t_booth_torch_4",
      "x": "smug"
     },
     {
      "say": "ace",
      "t": "t_booth_torch_5",
      "think": true
     }
    ],
    "t_booth_return_box": [
     {
      "say": "ace",
      "t": "t_booth_return_box_1"
     },
     {
      "say": "custodian",
      "t": "t_booth_return_box_2",
      "x": "sweat"
     },
     {
      "say": "ace",
      "t": "t_booth_return_box_3"
     },
     {
      "say": "custodian",
      "t": "t_booth_return_box_4",
      "x": "sweat"
     },
     {
      "say": "ace",
      "t": "t_booth_return_box_5",
      "think": true
     },
     {
      "say": "custodian",
      "t": "t_booth_return_box_6",
      "x": "smug"
     }
    ],
    "p_custodian_owl": [
     {
      "say": "custodian",
      "t": "p_custodian_owl_1",
      "x": "sweat"
     },
     {
      "say": "ace",
      "t": "p_custodian_owl_2",
      "think": true
     },
     {
      "say": "custodian",
      "t": "p_custodian_owl_3",
      "x": "sweat"
     }
    ],
    "p_custodian_scarf": [
     {
      "say": "custodian",
      "t": "p_custodian_scarf_1",
      "x": "smug"
     },
     {
      "say": "ace",
      "t": "p_custodian_scarf_2",
      "think": true
     }
    ],
    "p_custodian_default": [
     {
      "say": "custodian",
      "t": "p_custodian_default_1",
      "x": "normal"
     }
    ],
    "e_entrance": [
     {
      "say": null,
      "t": "e_entrance_1"
     }
    ],
    "x_entrance_return_box": [
     {
      "goto": "x_entrance_box_empty",
      "if": {
       "has": "owl"
      }
     },
     {
      "goto": "x_entrance_box_open",
      "if": {
       "flag": "box_key"
      }
     },
     {
      "say": null,
      "t": "x_entrance_return_box_1"
     },
     {
      "say": null,
      "t": "x_entrance_return_box_2"
     },
     {
      "say": "ace",
      "t": "x_entrance_return_box_3",
      "think": true
     },
     {
      "set": "box_seen"
     }
    ],
    "x_entrance_box_open": [
     {
      "say": null,
      "t": "x_entrance_box_open_1"
     },
     {
      "say": "ace",
      "t": "x_entrance_box_open_2"
     },
     {
      "get": "owl"
     },
     {
      "say": "ace",
      "t": "x_entrance_box_open_3",
      "think": true,
      "if": {
       "flag": "owl_twin"
      }
     },
     {
      "say": "ace",
      "t": "x_entrance_box_open_4",
      "think": true
     }
    ],
    "x_entrance_box_empty": [
     {
      "say": "ace",
      "t": "x_entrance_box_empty_1",
      "think": true
     }
    ],
    "x_entrance_camera": [
     {
      "say": null,
      "t": "x_entrance_camera_1"
     },
     {
      "say": "ace",
      "t": "x_entrance_camera_2",
      "think": true
     }
    ],
    "x_entrance_posters": [
     {
      "say": null,
      "t": "x_entrance_posters_1"
     },
     {
      "say": "ace",
      "t": "x_entrance_posters_2",
      "think": true
     }
    ],
    "x_entrance_door": [
     {
      "goto": "x_entrance_door_again",
      "if": {
       "flag": "door_stuck"
      }
     },
     {
      "say": null,
      "t": "x_entrance_door_1"
     },
     {
      "say": "ace",
      "t": "x_entrance_door_2"
     },
     {
      "say": null,
      "t": "x_entrance_door_3"
     },
     {
      "set": "door_stuck"
     }
    ],
    "x_entrance_door_again": [
     {
      "say": "ace",
      "t": "x_entrance_door_again_1",
      "think": true
     }
    ],
    "e_office": [
     {
      "say": null,
      "t": "e_office_1"
     },
     {
      "say": "director",
      "t": "e_office_2",
      "x": "shush"
     },
     {
      "say": "ace",
      "t": "e_office_3"
     },
     {
      "say": "director",
      "t": "e_office_4",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "e_office_5",
      "think": true
     }
    ],
    "x_office_sign": [
     {
      "say": null,
      "t": "x_office_sign_1"
     },
     {
      "say": "director",
      "t": "x_office_sign_2",
      "x": "shush"
     }
    ],
    "x_office_plant": [
     {
      "say": null,
      "t": "x_office_plant_1"
     },
     {
      "say": "director",
      "t": "x_office_plant_2",
      "x": "shush"
     },
     {
      "say": "ace",
      "t": "x_office_plant_3",
      "think": true
     }
    ],
    "x_office_phone": [
     {
      "say": null,
      "t": "x_office_phone_1"
     },
     {
      "say": "director",
      "t": "x_office_phone_2",
      "x": "normal"
     }
    ],
    "t_office_curator": [
     {
      "say": "ace",
      "t": "t_office_curator_1"
     },
     {
      "say": "director",
      "t": "t_office_curator_2",
      "x": "sad"
     },
     {
      "say": "director",
      "t": "t_office_curator_3",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "t_office_curator_4"
     },
     {
      "say": "director",
      "t": "t_office_curator_5",
      "x": "angry"
     },
     {
      "say": "director",
      "t": "t_office_curator_6",
      "x": "sad"
     }
    ],
    "t_office_message": [
     {
      "goto": "t_office_message_again",
      "if": {
       "has": "text"
      }
     },
     {
      "say": "director",
      "t": "t_office_message_1",
      "x": "normal"
     },
     {
      "say": null,
      "t": "t_office_message_2"
     },
     {
      "say": "ace",
      "t": "t_office_message_3"
     },
     {
      "say": "director",
      "t": "t_office_message_4",
      "x": "shush"
     },
     {
      "get": "text"
     },
     {
      "say": "ace",
      "t": "t_office_message_5",
      "think": true
     }
    ],
    "t_office_message_again": [
     {
      "say": "director",
      "t": "t_office_message_again_1",
      "x": "sad"
     }
    ],
    "t_office_keys": [
     {
      "say": "ace",
      "t": "t_office_keys_1"
     },
     {
      "say": "director",
      "t": "t_office_keys_2",
      "x": "normal"
     },
     {
      "say": "director",
      "t": "t_office_keys_3",
      "x": "shush"
     },
     {
      "say": "ace",
      "t": "t_office_keys_4"
     },
     {
      "say": "director",
      "t": "t_office_keys_5",
      "x": "sad"
     },
     {
      "set": "box_key"
     },
     {
      "say": "ace",
      "t": "t_office_keys_6",
      "think": true
     }
    ],
    "p_director_owl": [
     {
      "say": "director",
      "t": "p_director_owl_1",
      "x": "angry"
     },
     {
      "say": "director",
      "t": "p_director_owl_2",
      "x": "sad"
     }
    ],
    "p_director_default": [
     {
      "say": "director",
      "t": "p_director_default_1",
      "x": "shush"
     }
    ],
    "exit_hint": [
     {
      "say": "ace",
      "t": "exit_hint_1",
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
      "say": "ace",
      "t": "trial_5",
      "x": "sweat",
      "think": true
     },
     {
      "say": "prosecutor",
      "t": "trial_6",
      "x": "dramatic"
     },
     {
      "say": "prosecutor",
      "t": "trial_7",
      "x": "dramatic"
     },
     {
      "say": null,
      "t": "trial_8"
     },
     {
      "say": "judge",
      "t": "trial_9",
      "x": "surprised"
     },
     {
      "say": "student",
      "t": "trial_10",
      "x": "blush"
     },
     {
      "say": "ace",
      "t": "trial_11",
      "x": "confident"
     },
     {
      "say": "prosecutor",
      "t": "trial_12",
      "x": "normal"
     },
     {
      "say": "custodian",
      "t": "trial_13",
      "x": "smug"
     },
     {
      "say": "judge",
      "t": "trial_14",
      "x": "normal"
     },
     {
      "ce": "ce1"
     }
    ],
    "ce1_p1": [
     {
      "say": "ace",
      "t": "ce1_p1_1",
      "x": "point"
     },
     {
      "say": "custodian",
      "t": "ce1_p1_2",
      "x": "smug"
     },
     {
      "still": "st_protest",
      "shout": "protest"
     },
     {
      "say": "prosecutor",
      "t": "ce1_p1_3",
      "x": "dramatic"
     },
     {
      "say": "judge",
      "t": "ce1_p1_4",
      "x": "normal"
     }
    ],
    "ce1_p2": [
     {
      "say": "ace",
      "t": "ce1_p2_1"
     },
     {
      "say": "custodian",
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
      "say": "custodian",
      "t": "ce1_p3_2",
      "x": "smug"
     }
    ],
    "ce1_p4": [
     {
      "say": "ace",
      "t": "ce1_p4_1"
     },
     {
      "say": "custodian",
      "t": "ce1_p4_2",
      "x": "smug"
     },
     {
      "say": "prosecutor",
      "t": "ce1_p4_3",
      "x": "normal"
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
      "say": "judge",
      "t": "ce1_wrong_1",
      "x": "stern"
     },
     {
      "say": "ace",
      "t": "ce1_wrong_2",
      "x": "sweat",
      "think": true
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
      "say": "custodian",
      "t": "ce1_win_3",
      "x": "sweat"
     },
     {
      "say": null,
      "t": "ce1_win_4"
     },
     {
      "say": "prosecutor",
      "t": "ce1_win_5",
      "x": "sweat"
     },
     {
      "say": "custodian",
      "t": "ce1_win_6",
      "x": "smug"
     },
     {
      "say": "judge",
      "t": "ce1_win_7",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "ce1_win_8",
      "think": true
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
      "say": "custodian",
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
      "t": "ce2_p2_1"
     },
     {
      "say": "custodian",
      "t": "ce2_p2_2",
      "x": "normal"
     }
    ],
    "ce2_p3": [
     {
      "say": "ace",
      "t": "ce2_p3_1",
      "x": "point"
     },
     {
      "say": "custodian",
      "t": "ce2_p3_2",
      "x": "smug"
     },
     {
      "say": "prosecutor",
      "t": "ce2_p3_3",
      "x": "dramatic"
     }
    ],
    "ce2_p4": [
     {
      "say": "ace",
      "t": "ce2_p4_1"
     },
     {
      "say": "custodian",
      "t": "ce2_p4_2",
      "x": "normal"
     }
    ],
    "ce2_loop": [
     {
      "say": "judge",
      "t": "ce2_loop_1",
      "x": "sleepy"
     }
    ],
    "ce2_wrong": [
     {
      "say": "prosecutor",
      "t": "ce2_wrong_1",
      "x": "dramatic"
     },
     {
      "say": "judge",
      "t": "ce2_wrong_2",
      "x": "stern"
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
      "say": "custodian",
      "t": "ce2_win_3",
      "x": "sweat"
     },
     {
      "say": "student",
      "t": "ce2_win_4",
      "x": "blush"
     },
     {
      "say": "prosecutor",
      "t": "ce2_win_5",
      "x": "sweat"
     },
     {
      "say": "custodian",
      "t": "ce2_win_6",
      "x": "sweat"
     },
     {
      "say": "judge",
      "t": "ce2_win_7",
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
      "say": "custodian",
      "t": "ce3_p1_2",
      "x": "sweat"
     }
    ],
    "ce3_p2": [
     {
      "say": "ace",
      "t": "ce3_p2_1",
      "x": "point"
     },
     {
      "say": "custodian",
      "t": "ce3_p2_2",
      "x": "smug"
     },
     {
      "say": "custodian",
      "t": "ce3_p2_3",
      "x": "smug"
     },
     {
      "set": "ce3_beep"
     },
     {
      "say": "ace",
      "t": "ce3_p2_4",
      "think": true
     }
    ],
    "ce3_p2b": [
     {
      "say": "ace",
      "t": "ce3_p2b_1"
     },
     {
      "say": "custodian",
      "t": "ce3_p2b_2",
      "x": "smug"
     }
    ],
    "ce3_p3": [
     {
      "say": "ace",
      "t": "ce3_p3_1"
     },
     {
      "say": "custodian",
      "t": "ce3_p3_2",
      "x": "normal"
     },
     {
      "say": null,
      "t": "ce3_p3_3"
     }
    ],
    "ce3_hint": [
     {
      "say": "ace",
      "t": "ce3_hint_1",
      "think": true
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
      "say": "judge",
      "t": "ce3_wrong_1",
      "x": "stern"
     },
     {
      "say": "prosecutor",
      "t": "ce3_wrong_2",
      "x": "dramatic"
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
      "say": "ace",
      "t": "ce3_win_3",
      "x": "point"
     },
     {
      "say": "ace",
      "t": "ce3_win_4",
      "x": "confident"
     },
     {
      "say": "custodian",
      "t": "ce3_win_5",
      "x": "sweat"
     },
     {
      "say": "prosecutor",
      "t": "ce3_win_6",
      "x": "sweat"
     },
     {
      "say": "prosecutor",
      "t": "ce3_win_7",
      "x": "dramatic"
     },
     {
      "say": "judge",
      "t": "ce3_win_8",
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
      "say": "prosecutor",
      "t": "d1_win_4",
      "x": "faint"
     },
     {
      "say": null,
      "t": "d1_win_5"
     },
     {
      "say": "judge",
      "t": "d1_win_6",
      "x": "surprised"
     },
     {
      "say": "ace",
      "t": "d1_win_7",
      "x": "point"
     },
     {
      "say": "custodian",
      "t": "d1_win_8",
      "x": "sweat"
     },
     {
      "say": "judge",
      "t": "d1_win_9",
      "x": "normal"
     },
     {
      "ce": "ce4"
     }
    ],
    "ce4_p1": [
     {
      "say": "ace",
      "t": "ce4_p1_1"
     },
     {
      "say": "custodian",
      "t": "ce4_p1_2",
      "x": "smug"
     },
     {
      "say": "ace",
      "t": "ce4_p1_3",
      "think": true
     }
    ],
    "ce4_p2": [
     {
      "say": "ace",
      "t": "ce4_p2_1"
     },
     {
      "say": "custodian",
      "t": "ce4_p2_2",
      "x": "sweat"
     },
     {
      "say": "judge",
      "t": "ce4_p2_3",
      "x": "sleepy"
     }
    ],
    "ce4_p3": [
     {
      "say": "ace",
      "t": "ce4_p3_1",
      "x": "point"
     },
     {
      "say": "custodian",
      "t": "ce4_p3_2",
      "x": "smug"
     },
     {
      "say": "ace",
      "t": "ce4_p3_3",
      "think": true
     }
    ],
    "ce4_p4": [
     {
      "say": "ace",
      "t": "ce4_p4_1"
     },
     {
      "say": "custodian",
      "t": "ce4_p4_2",
      "x": "normal"
     }
    ],
    "ce4_loop": [
     {
      "say": "judge",
      "t": "ce4_loop_1",
      "x": "normal"
     }
    ],
    "ce4_wrong": [
     {
      "say": "custodian",
      "t": "ce4_wrong_1",
      "x": "smug"
     },
     {
      "say": "judge",
      "t": "ce4_wrong_2",
      "x": "stern"
     }
    ],
    "ce4_win": [
     {
      "still": "st_ace",
      "shout": "ace"
     },
     {
      "say": "ace",
      "t": "ce4_win_1",
      "x": "point"
     },
     {
      "say": "ace",
      "t": "ce4_win_2",
      "x": "confident"
     },
     {
      "say": "custodian",
      "t": "ce4_win_3",
      "x": "sweat"
     },
     {
      "say": "prosecutor",
      "t": "ce4_win_4",
      "x": "sweat"
     },
     {
      "say": null,
      "t": "ce4_win_5"
     },
     {
      "say": "judge",
      "t": "ce4_win_6",
      "x": "surprised"
     },
     {
      "demand": "d2"
     }
    ],
    "d2_wrong": [
     {
      "say": "judge",
      "t": "d2_wrong_1",
      "x": "stern"
     },
     {
      "say": "custodian",
      "t": "d2_wrong_2",
      "x": "smug"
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
      "x": "normal"
     },
     {
      "say": "director",
      "t": "d2_win_4",
      "x": "shush"
     },
     {
      "say": "judge",
      "t": "d2_win_5",
      "x": "surprised"
     },
     {
      "say": "director",
      "t": "d2_win_6",
      "x": "sad"
     },
     {
      "say": "custodian",
      "t": "d2_win_7",
      "x": "sweat"
     },
     {
      "say": "prosecutor",
      "t": "d2_win_8",
      "x": "dramatic"
     },
     {
      "say": "judge",
      "t": "d2_win_9",
      "x": "normal"
     },
     {
      "demand": "d3"
     }
    ],
    "d3_wrong": [
     {
      "say": "prosecutor",
      "t": "d3_wrong_1",
      "x": "dramatic"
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
      "say": "custodian",
      "t": "d3_win_3",
      "x": "sweat"
     },
     {
      "say": "prosecutor",
      "t": "d3_win_4",
      "x": "sweat"
     },
     {
      "say": "judge",
      "t": "d3_win_5",
      "x": "normal"
     },
     {
      "demand": "d4"
     }
    ],
    "d4_wrong": [
     {
      "say": "custodian",
      "t": "d4_wrong_1",
      "x": "smug"
     },
     {
      "say": "judge",
      "t": "d4_wrong_2",
      "x": "stern"
     }
    ],
    "d4_win": [
     {
      "still": "st_ace",
      "shout": "ace"
     },
     {
      "say": "ace",
      "t": "d4_win_1",
      "x": "point"
     },
     {
      "say": "ace",
      "t": "d4_win_2",
      "x": "confident"
     },
     {
      "say": "custodian",
      "t": "d4_win_3",
      "x": "sweat"
     },
     {
      "say": "ace",
      "t": "d4_win_4",
      "x": "point"
     },
     {
      "say": null,
      "t": "d4_win_5"
     },
     {
      "say": "custodian",
      "t": "d4_win_6",
      "x": "breakdown"
     },
     {
      "say": "custodian",
      "t": "d4_win_7",
      "x": "breakdown"
     },
     {
      "say": "director",
      "t": "d4_win_8",
      "x": "angry"
     },
     {
      "say": null,
      "t": "d4_win_9"
     },
     {
      "say": "prosecutor",
      "t": "d4_win_10",
      "x": "faint"
     },
     {
      "say": "judge",
      "t": "d4_win_11",
      "x": "normal"
     },
     {
      "say": "judge",
      "t": "d4_win_12",
      "x": "normal"
     },
     {
      "still": "st_verdict",
      "shout": "notguilty"
     },
     {
      "say": "judge",
      "t": "d4_win_13",
      "x": "normal"
     },
     {
      "court": false
     },
     {
      "bg": "bg_entrance"
     },
     {
      "show": null
     },
     {
      "say": null,
      "t": "d4_win_14"
     },
     {
      "say": "student",
      "t": "d4_win_15",
      "x": "happy"
     },
     {
      "say": "student",
      "t": "d4_win_16",
      "x": "happy"
     },
     {
      "say": "ace",
      "t": "d4_win_17",
      "x": "sweat"
     },
     {
      "say": "student",
      "t": "d4_win_18",
      "x": "cry"
     },
     {
      "say": "ace",
      "t": "d4_win_19",
      "x": "confident"
     },
     {
      "say": "ace",
      "t": "d4_win_20",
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
