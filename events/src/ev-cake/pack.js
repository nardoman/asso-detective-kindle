ACEDET.addPack({
 "format": 1,
 "id": "ev-cake",
 "version": [
  1,
  0,
  0
 ],
 "cases": [
  {
   "id": "cake",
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
    }
   },
   "evidence": {
    "label": {
     "icon": "ev_label"
    },
    "napkin": {
     "icon": "ev_napkin"
    }
   },
   "locations": {
    "breakroom": {
     "bg": "bg_breakroom",
     "idle": "idle_breakroom",
     "hotspots": [
      {
       "id": "fridge",
       "spot": "fridge",
       "script": "x_fridge"
      },
      {
       "id": "table",
       "spot": "table",
       "script": "x_table"
      },
      {
       "id": "bin",
       "spot": "bin",
       "script": "x_bin"
      }
     ]
    }
   },
   "moves": [
    "breakroom"
   ],
   "exit": {
    "if": {
     "all": [
      {
       "has": "label"
      },
      {
       "has": "napkin"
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
     "witness": "prosecutor",
     "loop": "ce1_loop",
     "wrong": "ce1_wrong",
     "statements": [
      {
       "id": "s1",
       "t": "ce1_s1",
       "x": "dramatic",
       "press": "ce1_p1"
      },
      {
       "id": "s2",
       "t": "ce1_s2",
       "x": "normal",
       "press": "ce1_p2",
       "solve": {
        "ev": "napkin",
        "script": "ce1_win"
       }
      },
      {
       "id": "s3",
       "t": "ce1_s3",
       "x": "dramatic",
       "press": "ce1_p3"
      }
     ]
    }
   },
   "demands": {
    "d1": {
     "prompt": "d1",
     "answer": [
      "label"
     ],
     "script": "d1_win",
     "wrong": "d1_wrong"
    }
   },
   "start": "prologue",
   "wrong": "wrong_default",
   "gameover": "gameover",
   "scripts": {
    "prologue": [
     {
      "bg": "bg_breakroom"
     },
     {
      "say": null,
      "t": "pro_1"
     },
     {
      "say": "judge",
      "t": "pro_2",
      "x": "surprised"
     },
     {
      "say": "student",
      "t": "pro_3",
      "x": "cry"
     },
     {
      "say": "ace",
      "t": "pro_4",
      "think": true
     },
     {
      "say": "student",
      "t": "pro_5",
      "x": "blush"
     },
     {
      "say": "judge",
      "t": "pro_6",
      "x": "stern"
     },
     {
      "say": "ace",
      "t": "pro_7",
      "x": "confident"
     },
     {
      "investigate": "breakroom"
     }
    ],
    "x_fridge": [
     {
      "goto": "x_fridge_again",
      "if": {
       "has": "label"
      }
     },
     {
      "say": null,
      "t": "x_fridge_1"
     },
     {
      "say": null,
      "t": "x_fridge_2"
     },
     {
      "say": "ace",
      "t": "x_fridge_3",
      "think": true
     },
     {
      "get": "label"
     }
    ],
    "x_fridge_again": [
     {
      "say": "ace",
      "t": "x_fridge_again_1",
      "think": true
     }
    ],
    "x_table": [
     {
      "goto": "x_table_again",
      "if": {
       "has": "napkin"
      }
     },
     {
      "say": null,
      "t": "x_table_1"
     },
     {
      "say": null,
      "t": "x_table_2"
     },
     {
      "say": "ace",
      "t": "x_table_3",
      "think": true
     },
     {
      "get": "napkin"
     }
    ],
    "x_table_again": [
     {
      "say": "ace",
      "t": "x_table_again_1",
      "think": true
     }
    ],
    "x_bin": [
     {
      "say": null,
      "t": "x_bin_1"
     },
     {
      "say": "ace",
      "t": "x_bin_2",
      "think": true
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
      "say": "prosecutor",
      "t": "trial_3",
      "x": "dramatic"
     },
     {
      "say": "ace",
      "t": "trial_4",
      "x": "point"
     },
     {
      "say": "prosecutor",
      "t": "trial_5",
      "x": "dramatic"
     },
     {
      "say": "judge",
      "t": "trial_6",
      "x": "sleepy"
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
      "say": "prosecutor",
      "t": "ce1_p1_2",
      "x": "dramatic"
     }
    ],
    "ce1_p2": [
     {
      "say": "ace",
      "t": "ce1_p2_1",
      "x": "normal"
     },
     {
      "say": "prosecutor",
      "t": "ce1_p2_2",
      "x": "sweat"
     }
    ],
    "ce1_p3": [
     {
      "say": "ace",
      "t": "ce1_p3_1",
      "x": "point"
     },
     {
      "say": "prosecutor",
      "t": "ce1_p3_2",
      "x": "sweat"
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
      "say": "prosecutor",
      "t": "ce1_win_3",
      "x": "sweat"
     },
     {
      "say": "judge",
      "t": "ce1_win_4",
      "x": "surprised"
     },
     {
      "say": "prosecutor",
      "t": "ce1_win_5",
      "x": "dramatic"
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
      "say": "judge",
      "t": "d1_win_2",
      "x": "surprised"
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
      "say": "student",
      "t": "d1_win_6",
      "x": "happy"
     },
     {
      "still": "st_verdict",
      "shout": "notguilty"
     },
     {
      "say": "judge",
      "t": "d1_win_7",
      "x": "normal"
     },
     {
      "say": "ace",
      "t": "d1_win_8",
      "x": "confident",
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
