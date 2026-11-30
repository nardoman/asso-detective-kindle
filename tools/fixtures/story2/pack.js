ACEDET.addPack({"format": 1, "id": "story2", "version": [1, 0, 0],
 "stories": [{"id": "s2", "order": 1, "episodes": ["a", "b"]}],
 "cases": [{
  "id": "a", "order": 1,
  "chars": {
   "ace": {"seat": "defense", "x": ["normal", "confident", "sweat", "point"]},
   "judge": {"seat": "judge", "x": ["normal", "surprised", "stern", "sleepy"]}
  },
  "evidence": {"key": {"icon": "ev_list"}},
  "locations": {},
  "moves": [],
  "ces": {},
  "demands": {},
  "start": "prologue", "wrong": "wrong_default", "gameover": "gameover",
  "scripts": {
   "prologue": [{"say": "ace", "x": "normal", "t": "a_1"}, {"get": "key"}, {"set": "met"},
                {"say": "judge", "x": "normal", "t": "a_2"}, {"end": "win"}],
   "wrong_default": [{"say": "judge", "x": "stern", "t": "wrong_1"}],
   "gameover": [{"say": "judge", "x": "stern", "t": "go_1"}, {"still": "st_verdict", "shout": "guilty"}]
  }
 }, {
  "id": "b", "order": 2,
  "carry": {"ev": ["key"], "flags": ["met"]},
  "chars": {
   "ace": {"seat": "defense", "x": ["normal", "confident", "sweat", "point"]},
   "student": {"seat": "defense", "x": ["normal", "blush", "happy", "cry"]},
   "judge": {"seat": "judge", "x": ["normal", "surprised", "stern", "sleepy"]}
  },
  "evidence": {"key": {"icon": "ev_list"}},
  "locations": {
   "lab": {"bg": "bg_manuscripts",
    "people": [
     {"who": "student", "x": "normal",
      "topics": [{"id": "chat", "script": "t_chat"}],
      "present": {"key": "p_student_key"}, "presentDefault": "p_student_default"},
     {"who": "judge", "x": "normal",
      "topics": [{"id": "met", "script": "t_met", "if": {"flag": "met"}}],
      "present": {"key": "p_judge_key"}, "presentDefault": "p_judge_default"}]}
  },
  "moves": ["lab"],
  "exit": {"if": {"has": "key"}, "label": "done", "script": "finale"},
  "ces": {},
  "demands": {},
  "start": "prologue", "wrong": "wrong_default", "gameover": "gameover",
  "scripts": {
   "prologue": [{"say": "ace", "x": "normal", "t": "b_1"}, {"investigate": "lab"}],
   "t_chat": [{"say": "student", "x": "happy", "t": "chat_1"}],
   "t_met": [{"say": "judge", "x": "surprised", "t": "met_1"}],
   "p_student_key": [{"say": "student", "x": "blush", "t": "student_key"}],
   "p_student_default": [{"say": "student", "t": "student_default"}],
   "p_judge_key": [{"say": "judge", "x": "stern", "t": "judge_key"}],
   "p_judge_default": [{"say": "judge", "x": "sleepy", "t": "judge_default"}],
   "finale": [{"say": "ace", "x": "confident", "t": "end_1"}, {"end": "win"}],
   "wrong_default": [{"say": "judge", "x": "stern", "t": "wrong_1"}],
   "gameover": [{"say": "judge", "x": "stern", "t": "go_1"}, {"still": "st_verdict", "shout": "guilty"}]
  }
 }]});
