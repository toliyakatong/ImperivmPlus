"""Gameplay edits. Each operation replaces original lines [start:end] with bytes.
The input and reconstructed output must match the recorded SHA-256 hashes.
No full copy of existing game files is required.
"""
PATCHES = [
    {
        'name': 'DATA\\SUBAI\\CURSE_COMBAT_ENGAGE.VS',
        'group': 'priest',
        'action': 'add',
        'orig_sha256': None,
        'sha256': 'e33bb15aced90c836fca52bd314c1224393757fb5d87972f845aada7ef1dc763',
        'size': 3056,
        'edits': [
            (0, 0, (
                b'// void, Obj This\r\n'
                b'// Auto-cast version of the curse command, used while the shaman / enchantress\r\n'
                b'// is ENGAGED.  unit_engage.vs would walk the caster into melee and swing for\r\n'
                b'// 1 damage; this script keeps him at spell range and curses instead.\r\n'
                b'\r\n'
                b'Druid this;\r\n'
                b'Unit tgt, alt;\r\n'
                b'int cost;\r\n'
                b'Obj hInvalid;\r\n'
                b'Query qPick;\r\n'
                b'ObjList olPick;\r\n'
                b'Obj uPick;\r\n'
                b'Obj lastTgt;\r\n'
                b'int nPick, kPick, idxPick, startPick, passPick;\r\n'
                b'\r\n'
                b'this = This.AsDruid();\r\n'
                b'if (!.IsValid) return;\r\n'
                b'\r\n'
                b'lastTgt = hInvalid;\r\n'
                b'cost = GetCmdStaminaCost("curse");\r\n'
                b'if (cost < 1) cost = 1;\r\n'
                b'\r\n'
                b'while (.IsAlive)\r\n'
                b'{\r\n'
                b'\tif (.stamina < cost)\r\n'
                b'\t{\t// no stamina: recover in place instead of charging the enemy\r\n'
                b'\t\t.Idle(500);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\t// Pick a RANDOM enemy nearby.  Every caster used to lock onto the same\r\n'
                b'\t// "best" target, so a group of shamans all cursed one unit and wasted the\r\n'
                b'\t// rest.  A random start index (and skipping whatever we cursed last round)\r\n'
                b'\t// spreads the curses over the whole enemy squad.\r\n'
                b'\ttgt = hInvalid;\r\n'
                b'\tqPick = ObjsInRange(this, "Unit", .range + .sight);\r\n'
                b'\tolPick = qPick.GetObjList();\r\n'
                b'\tnPick = olPick.count;\r\n'
                b'\tstartPick = 0;\r\n'
                b'\tif (nPick > 0) startPick = rand(nPick);\r\n'
                b'\tfor (passPick = 0; passPick < 2; passPick += 1)\r\n'
                b'\t{\r\n'
                b'\t\tfor (kPick = 0; kPick < nPick; kPick += 1)\r\n'
                b'\t\t{\r\n'
                b'\t\t\tidxPick = startPick + kPick;\r\n'
                b'\t\t\tif (idxPick >= nPick) idxPick -= nPick;\r\n'
                b'\t\t\tuPick = olPick[idxPick];\r\n'
                b'\t\t\tif (!uPick.IsValid) continue;\r\n'
                b'\t\t\tif (!uPick.IsAlive) continue;\r\n'
                b'\t\t\tif (!.IsEnemy(uPick)) continue;\r\n'
                b'\t\t\tif (passPick == 0) if (lastTgt.IsValid) if (uPick == lastTgt) continue;\r\n'
                b'\t\t\ttgt = uPick.AsUnit;\r\n'
                b'\t\t\tbreak;\r\n'
                b'\t\t}\r\n'
                b'\t\tif (tgt.IsAlive) break;\r\n'
                b'\t}\r\n'
                b'\t// last resort: the engine picker (target just outside the scan radius)\r\n'
                b'\tif (!tgt.IsAlive) tgt = .GetBestCurseTarget.AsUnit;\r\n'
                b'\tif (!tgt.IsAlive) tgt = .BestTargetInSquadSight.AsUnit;\r\n'
                b'\r\n'
                b'\tif (!tgt.IsAlive())\r\n'
                b'\t{\t// nothing worth cursing in sight: stay close to the hero\r\n'
                b'\t\tif (.hero.IsValid) if (.DistTo(.hero) > 200)\r\n'
                b'\t\t{\r\n'
                b'\t\t\t.Goto(.hero, 200, 2000, false, -1);\r\n'
                b'\t\t\tcontinue;\r\n'
                b'\t\t}\r\n'
                b'\t\t.Idle(400);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\tif (!.IsEnemy(tgt))\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(400);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\tif (tgt.InHolder)\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(400);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\tif (!.CanSee(tgt))\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(400);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\t// IsCursed() is unreliable on this build (it reads an anim/timer slot, not the\r\n'
                b'\t// state bit Curse() writes), so re-casting is throttled by stamina + cast time\r\n'
                b'\r\n'
                b'\tif (!.InRange(tgt))\r\n'
                b'\t{\t// walk up to spell range, then re-check on the next pass\r\n'
                b'\t\t.GotoAttack(tgt, 2000, false, 2500);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\tif (.stamina < cost)\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(300);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\t.SetLastAttackTime();\r\n'
                b'\tif (!.IsVisible) .SetVisible(true);\r\n'
                b'\t.StartAnim(17, tgt.pos);\r\n'
                b'\tSleep(.TimeToActionMoment());\r\n'
                b'\r\n'
                b'\tif (tgt.IsAlive)\r\n'
                b'\tif (.IsEnemy(tgt))\r\n'
                b'\tif (!tgt.InHolder)\r\n'
                b'\tif (.CanSee(tgt))\r\n'
                b'\tif (.stamina >= cost)\r\n'
                b'\t{\r\n'
                b'\t\t.SetVisible(true); .SetLastAttackTime();\r\n'
                b'\t\t.SetStamina(.stamina - cost);\r\n'
                b'\t\ttgt.Curse();\r\n'
                b'\t\tlastTgt = tgt;\r\n'
                b'\t}\r\n'
                b'\tSleep(.TimeToAnimFinish());\r\n'
                b'\tSleep(rand(150) + 50); // spread the shamans out, they all cast on the same frame otherwise\r\n'
                b'}\r\n'
            )),
        ],
    },
    {
        'name': 'DATA\\SUBAI\\CURSE_COMBAT_ATTACK.VS',
        'group': 'priest',
        'action': 'add',
        'orig_sha256': None,
        'sha256': '6385c781f765be551159fe68e2eff0b4b22f1a06d7d43a477352c3c0e3359745',
        'size': 3192,
        'edits': [
            (0, 0, (
                b'// void, Obj This, Obj u\r\n'
                b'// Attack variant of the auto-curse script.  The player right-clicked a specific\r\n'
                b'// enemy, so that one is tried first; once it is cursed (or dead) the caster\r\n'
                b'// falls back to picking targets on its own.\r\n'
                b'\r\n'
                b'Druid this;\r\n'
                b'Unit tgt, preferred, alt;\r\n'
                b'int cost;\r\n'
                b'Obj hInvalid;\r\n'
                b'Query qPick;\r\n'
                b'ObjList olPick;\r\n'
                b'Obj uPick;\r\n'
                b'Obj lastTgt;\r\n'
                b'int nPick, kPick, idxPick, startPick, passPick;\r\n'
                b'\r\n'
                b'this = This.AsDruid();\r\n'
                b'if (!.IsValid) return;\r\n'
                b'\r\n'
                b'lastTgt = hInvalid;\r\n'
                b'cost = GetCmdStaminaCost("curse");\r\n'
                b'if (cost < 1) cost = 1;\r\n'
                b'\r\n'
                b'preferred = u.AsUnit;\r\n'
                b'\r\n'
                b'while (.IsAlive)\r\n'
                b'{\r\n'
                b'\tif (.stamina < cost)\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(500);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\t// the unit the player right-clicked wins while it is still worth cursing;\r\n'
                b'\t// after that we spread the curses around at random\r\n'
                b'\ttgt = preferred;\r\n'
                b'\tif (!tgt.IsAlive) tgt = hInvalid;\r\n'
                b'\tif (tgt.IsValid) if (!.IsEnemy(tgt)) tgt = hInvalid;\r\n'
                b'\tif (tgt.IsValid) if (lastTgt.IsValid) if (tgt == lastTgt) tgt = hInvalid;\r\n'
                b'\tif (!tgt.IsAlive)\r\n'
                b'\t{\r\n'
                b'\t\t// Pick a RANDOM enemy nearby.  Every caster used to lock onto the same\r\n'
                b'\t\t// "best" target, so a group of shamans all cursed one unit and wasted the\r\n'
                b'\t\t// rest.  A random start index (and skipping whatever we cursed last round)\r\n'
                b'\t\t// spreads the curses over the whole enemy squad.\r\n'
                b'\t\ttgt = hInvalid;\r\n'
                b'\t\tqPick = ObjsInRange(this, "Unit", .range + .sight);\r\n'
                b'\t\tolPick = qPick.GetObjList();\r\n'
                b'\t\tnPick = olPick.count;\r\n'
                b'\t\tstartPick = 0;\r\n'
                b'\t\tif (nPick > 0) startPick = rand(nPick);\r\n'
                b'\t\tfor (passPick = 0; passPick < 2; passPick += 1)\r\n'
                b'\t\t{\r\n'
                b'\t\t\tfor (kPick = 0; kPick < nPick; kPick += 1)\r\n'
                b'\t\t\t{\r\n'
                b'\t\t\t\tidxPick = startPick + kPick;\r\n'
                b'\t\t\t\tif (idxPick >= nPick) idxPick -= nPick;\r\n'
                b'\t\t\t\tuPick = olPick[idxPick];\r\n'
                b'\t\t\t\tif (!uPick.IsValid) continue;\r\n'
                b'\t\t\t\tif (!uPick.IsAlive) continue;\r\n'
                b'\t\t\t\tif (!.IsEnemy(uPick)) continue;\r\n'
                b'\t\t\t\tif (passPick == 0) if (lastTgt.IsValid) if (uPick == lastTgt) continue;\r\n'
                b'\t\t\t\ttgt = uPick.AsUnit;\r\n'
                b'\t\t\t\tbreak;\r\n'
                b'\t\t\t}\r\n'
                b'\t\t\tif (tgt.IsAlive) break;\r\n'
                b'\t\t}\r\n'
                b'\t\t// last resort: the engine picker (target just outside the scan radius)\r\n'
                b'\t\tif (!tgt.IsAlive) tgt = .GetBestCurseTarget.AsUnit;\r\n'
                b'\t\tif (!tgt.IsAlive) tgt = .BestTargetInSquadSight.AsUnit;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\tif (!tgt.IsAlive())\r\n'
                b'\t{\r\n'
                b'\t\tif (.hero.IsValid) if (.DistTo(.hero) > 200)\r\n'
                b'\t\t{\r\n'
                b'\t\t\t.Goto(.hero, 200, 2000, false, -1);\r\n'
                b'\t\t\tcontinue;\r\n'
                b'\t\t}\r\n'
                b'\t\t.Idle(400);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\tif (!.IsEnemy(tgt))\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(400);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\tif (tgt.InHolder)\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(400);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\tif (!.CanSee(tgt))\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(400);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\t// IsCursed() is unreliable on this build (it reads an anim/timer slot, not the\r\n'
                b'\t// state bit Curse() writes), so re-casting is throttled by stamina + cast time\r\n'
                b'\r\n'
                b'\tif (!.InRange(tgt))\r\n'
                b'\t{\r\n'
                b'\t\t.GotoAttack(tgt, 2000, false, 2500);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\tif (.stamina < cost) { .Idle(300); continue; }\r\n'
                b'\r\n'
                b'\t.SetLastAttackTime();\r\n'
                b'\tif (!.IsVisible) .SetVisible(true);\r\n'
                b'\t.StartAnim(17, tgt.pos);\r\n'
                b'\tSleep(.TimeToActionMoment());\r\n'
                b'\r\n'
                b'\tif (tgt.IsAlive)\r\n'
                b'\tif (.IsEnemy(tgt))\r\n'
                b'\tif (!tgt.InHolder)\r\n'
                b'\tif (.CanSee(tgt))\r\n'
                b'\tif (.stamina >= cost)\r\n'
                b'\t{\r\n'
                b'\t\t.SetVisible(true); .SetLastAttackTime();\r\n'
                b'\t\t.SetStamina(.stamina - cost);\r\n'
                b'\t\ttgt.Curse();\r\n'
                b'\t\tlastTgt = tgt;\r\n'
                b'\t}\r\n'
                b'\tSleep(.TimeToAnimFinish());\r\n'
                b'\tSleep(rand(150) + 50);\r\n'
                b'}\r\n'
            )),
        ],
    },
    {
        'name': 'DATA\\SUBAI\\CRIPPLE_COMBAT_ENGAGE.VS',
        'group': 'priest',
        'action': 'add',
        'orig_sha256': None,
        'sha256': '5b46d77120fb5065f352c7c1b7041aa95f3b600f95d9de700ece4e28557aed5d',
        'size': 1572,
        'edits': [
            (0, 0, (
                b'// void, Obj This\r\n'
                b"// Auto-cast version of the cripple command (drains the target's stamina),\r\n"
                b'// used while the Egyptian priest is ENGAGED. Mirrors epriest_cripple.vs but\r\n'
                b'// picks its own target instead of waiting for the player.\r\n'
                b'\r\n'
                b'Druid this;\r\n'
                b'Unit tgt;\r\n'
                b'int cost;\r\n'
                b'\r\n'
                b'this = This.AsDruid();\r\n'
                b'if (!.IsValid) return;\r\n'
                b'if (!.HasSpecial(cripple)) return;\r\n'
                b'\r\n'
                b'cost = GetCmdStaminaCost("cripple");\r\n'
                b'if (cost < 1) cost = 1;\r\n'
                b'\r\n'
                b'while (.IsAlive)\r\n'
                b'{\r\n'
                b'\tif (.stamina < cost)\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(500);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\ttgt = .GetBestCrippleTarget.AsUnit;\r\n'
                b'\r\n'
                b'\tif (!tgt.IsAlive())\r\n'
                b'\t{\r\n'
                b'\t\tif (.hero.IsValid) if (.DistTo(.hero) > 200)\r\n'
                b'\t\t{\r\n'
                b'\t\t\t.Goto(.hero, 200, 2000, false, -1);\r\n'
                b'\t\t\tcontinue;\r\n'
                b'\t\t}\r\n'
                b'\t\t.Idle(400);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\tif (!.IsEnemy(tgt))          { .Idle(400); continue; }\r\n'
                b'\tif (tgt.InHolder)            { .Idle(400); continue; }\r\n'
                b'\tif (!.CanSee(tgt))           { .Idle(400); continue; }\r\n'
                b'\tif (tgt.stamina <= 0)        { .Idle(400); continue; }\r\n'
                b'\tif (tgt.IsHeirOf("RamUnit")) { .Idle(400); continue; }\r\n'
                b'\r\n'
                b'\tif (!.InRange(tgt))\r\n'
                b'\t{\r\n'
                b'\t\t.GotoAttack(tgt, 2000, false, 2500);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\tif (.stamina < cost) { .Idle(300); continue; }\r\n'
                b'\r\n'
                b'\t.SetLastAttackTime();\r\n'
                b'\tif (!.IsVisible) .SetVisible(true);\r\n'
                b'\t.StartAnim(17, tgt.pos);\r\n'
                b'\tSleep(.TimeToActionMoment());\r\n'
                b'\r\n'
                b'\tif (tgt.IsAlive)\r\n'
                b'\tif (.IsEnemy(tgt))\r\n'
                b'\tif (!tgt.InHolder)\r\n'
                b'\tif (.CanSee(tgt))\r\n'
                b'\tif (.stamina >= cost)\r\n'
                b'\t{\r\n'
                b'\t\t.SetVisible(true); .SetLastAttackTime();\r\n'
                b'\t\t.SetStamina(.stamina - cost);\r\n'
                b'\t\ttgt.SetStamina(0);\r\n'
                b'\t\tCreateFeedback("StaminaLoss", tgt);\r\n'
                b'\t}\r\n'
                b'\tSleep(.TimeToAnimFinish());\r\n'
                b'\tSleep(rand(150) + 50);\r\n'
                b'}\r\n'
            )),
        ],
    },
    {
        'name': 'DATA\\SUBAI\\CRIPPLE_COMBAT_ATTACK.VS',
        'group': 'priest',
        'action': 'add',
        'orig_sha256': None,
        'sha256': 'ce6e3e04cea0e16e297d0f419b7e4adc7f35795dc085ae0c642f88324f7031c5',
        'size': 1826,
        'edits': [
            (0, 0, (
                b'// void, Obj This, Obj u\r\n'
                b'// Attack variant of the auto-cripple script. The right-clicked enemy is\r\n'
                b'// drained first; afterwards the priest keeps draining whoever is in reach.\r\n'
                b'\r\n'
                b'Druid this;\r\n'
                b'Unit tgt, preferred;\r\n'
                b'int cost;\r\n'
                b'\r\n'
                b'this = This.AsDruid();\r\n'
                b'if (!.IsValid) return;\r\n'
                b'if (!.HasSpecial(cripple)) return;\r\n'
                b'\r\n'
                b'cost = GetCmdStaminaCost("cripple");\r\n'
                b'if (cost < 1) cost = 1;\r\n'
                b'\r\n'
                b'preferred = u.AsUnit;\r\n'
                b'\r\n'
                b'while (.IsAlive)\r\n'
                b'{\r\n'
                b'\tif (.stamina < cost)\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(500);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\ttgt = preferred;\r\n'
                b'\tif (!tgt.IsAlive())\r\n'
                b'\t\ttgt = .GetBestCrippleTarget.AsUnit;\r\n'
                b'\telse if (!.IsEnemy(tgt))\r\n'
                b'\t\ttgt = .GetBestCrippleTarget.AsUnit;\r\n'
                b'\telse if (tgt.stamina <= 0)\r\n'
                b'\t\ttgt = .GetBestCrippleTarget.AsUnit;\r\n'
                b'\telse if (tgt.IsHeirOf("RamUnit"))\r\n'
                b'\t\ttgt = .GetBestCrippleTarget.AsUnit;\r\n'
                b'\r\n'
                b'\tif (!tgt.IsAlive())\r\n'
                b'\t{\r\n'
                b'\t\tif (.hero.IsValid) if (.DistTo(.hero) > 200)\r\n'
                b'\t\t{\r\n'
                b'\t\t\t.Goto(.hero, 200, 2000, false, -1);\r\n'
                b'\t\t\tcontinue;\r\n'
                b'\t\t}\r\n'
                b'\t\t.Idle(400);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\tif (!.IsEnemy(tgt))\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(400);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\tif (tgt.InHolder)\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(400);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\tif (!.CanSee(tgt))\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(400);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\tif (tgt.stamina <= 0)\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(400);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\tif (tgt.IsHeirOf("RamUnit"))\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(400);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\tif (!.InRange(tgt))\r\n'
                b'\t{\r\n'
                b'\t\t.GotoAttack(tgt, 2000, false, 2500);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\tif (.stamina < cost)\r\n'
                b'\t{\r\n'
                b'\t\t.Idle(300);\r\n'
                b'\t\tcontinue;\r\n'
                b'\t}\r\n'
                b'\r\n'
                b'\t.SetLastAttackTime();\r\n'
                b'\tif (!.IsVisible) .SetVisible(true);\r\n'
                b'\t.StartAnim(17, tgt.pos);\r\n'
                b'\tSleep(.TimeToActionMoment());\r\n'
                b'\r\n'
                b'\tif (tgt.IsAlive)\r\n'
                b'\tif (.IsEnemy(tgt))\r\n'
                b'\tif (!tgt.InHolder)\r\n'
                b'\tif (.CanSee(tgt))\r\n'
                b'\tif (.stamina >= cost)\r\n'
                b'\t{\r\n'
                b'\t\t.SetVisible(true); .SetLastAttackTime();\r\n'
                b'\t\t.SetStamina(.stamina - cost);\r\n'
                b'\t\ttgt.SetStamina(0);\r\n'
                b'\t\tCreateFeedback("StaminaLoss", tgt);\r\n'
                b'\t}\r\n'
                b'\tSleep(.TimeToAnimFinish());\r\n'
                b'\tSleep(rand(150) + 50);\r\n'
                b'}\r\n'
            )),
        ],
    },
    {
        'name': 'DATA\\SUBAI\\SHAMAN_IDLE.VS',
        'group': 'priest',
        'action': 'replace',
        'orig_sha256': '967b47c53b4c895fbe771025ade2c05cefeda9c46ccc90202b94f367c760fe00',
        'sha256': '162b381181bf4b55128055e35cf55bce353fd970ec65720e7360b16c2297be6a',
        'size': 8092,
        'edits': [
            (15, 15, (
                b'Query qPick;\r\n'
                b'ObjList olPick;\r\n'
                b'Obj uPick;\r\n'
                b'Obj lastTgt;\r\n'
                b'int nPick, kPick, idxPick, startPick, passPick;\r\n'
            )),
            (28, 29, (
                b'bCanCurse = true; // was .HasSpecial(curse), which is false for the shaman -> never auto-cursed\r\n'
            )),
            (33, 34, (
                b'lastTgt = hInvalid;\r\n'
                b'// Pick a RANDOM enemy nearby.  Every caster used to lock onto the same\r\n'
                b'// "best" target, so a group of shamans all cursed one unit and wasted the\r\n'
                b'// rest.  A random start index (and skipping whatever we cursed last round)\r\n'
                b'// spreads the curses over the whole enemy squad.\r\n'
                b'tgt = hInvalid;\r\n'
                b'qPick = ObjsInRange(this, "Unit", .range + .sight);\r\n'
                b'olPick = qPick.GetObjList();\r\n'
                b'nPick = olPick.count;\r\n'
                b'startPick = 0;\r\n'
                b'if (nPick > 0) startPick = rand(nPick);\r\n'
                b'for (passPick = 0; passPick < 2; passPick += 1)\r\n'
                b'{\r\n'
                b'\tfor (kPick = 0; kPick < nPick; kPick += 1)\r\n'
                b'\t{\r\n'
                b'\t\tidxPick = startPick + kPick;\r\n'
                b'\t\tif (idxPick >= nPick) idxPick -= nPick;\r\n'
                b'\t\tuPick = olPick[idxPick];\r\n'
                b'\t\tif (!uPick.IsValid) continue;\r\n'
                b'\t\tif (!uPick.IsAlive) continue;\r\n'
                b'\t\tif (!.IsEnemy(uPick)) continue;\r\n'
                b'\t\tif (passPick == 0) if (lastTgt.IsValid) if (uPick == lastTgt) continue;\r\n'
                b'\t\ttgt = uPick.AsUnit;\r\n'
                b'\t\tbreak;\r\n'
                b'\t}\r\n'
                b'\tif (tgt.IsAlive) break;\r\n'
                b'}\r\n'
                b'// last resort: the engine picker (target just outside the scan radius)\r\n'
                b'if (!tgt.IsAlive) tgt = .GetBestCurseTarget.AsUnit;\r\n'
                b'if (!tgt.IsAlive) tgt = .BestTargetInSquadSight.AsUnit;\r\n'
            )),
            (87, 88, (
                b'\t\tif (.hero.IsValid)\r\n'
                b'\t\t{\r\n'
                b'\t\t\tif (tgt.DistTo(.hero) > .range + .sight) break;\r\n'
                b'\t\t}\r\n'
                b'\t\telse\r\n'
                b'\t\t{\r\n'
                b'\t\t\tif (tgt.DistTo(.pos) > .range + .sight) break;\r\n'
                b'\t\t}\r\n'
            )),
            (91, 92, (
                b'\t\t\t// IsCursed() reads a different state field than Curse() writes on this\r\n'
                b'\t\t\t// build, so it can never be trusted here. Repeat casting is throttled by\r\n'
                b'\t\t\t// the stamina cost and the cast animation instead.\r\n'
            )),
            (115, 116, (
                b'\t\t\tSleep(.TimeToActionMoment());\r\n'
            )),
            (127, 127, (
                b'\t\t\t\tlastTgt = tgt;\r\n'
                b'\t\t\t\ttgt = hInvalid; /// re-pick the target next round\r\n'
            )),
            (191, 192, (
                b'\t\t\t{\r\n'
                b'\t\t\t\t// Pick a RANDOM enemy nearby.  Every caster used to lock onto the same\r\n'
                b'\t\t\t\t// "best" target, so a group of shamans all cursed one unit and wasted the\r\n'
                b'\t\t\t\t// rest.  A random start index (and skipping whatever we cursed last round)\r\n'
                b'\t\t\t\t// spreads the curses over the whole enemy squad.\r\n'
                b'\t\t\t\ttgt = hInvalid;\r\n'
                b'\t\t\t\tqPick = ObjsInRange(this, "Unit", .range + .sight);\r\n'
                b'\t\t\t\tolPick = qPick.GetObjList();\r\n'
                b'\t\t\t\tnPick = olPick.count;\r\n'
                b'\t\t\t\tstartPick = 0;\r\n'
                b'\t\t\t\tif (nPick > 0) startPick = rand(nPick);\r\n'
                b'\t\t\t\tfor (passPick = 0; passPick < 2; passPick += 1)\r\n'
                b'\t\t\t\t{\r\n'
                b'\t\t\t\t\tfor (kPick = 0; kPick < nPick; kPick += 1)\r\n'
                b'\t\t\t\t\t{\r\n'
                b'\t\t\t\t\t\tidxPick = startPick + kPick;\r\n'
                b'\t\t\t\t\t\tif (idxPick >= nPick) idxPick -= nPick;\r\n'
                b'\t\t\t\t\t\tuPick = olPick[idxPick];\r\n'
                b'\t\t\t\t\t\tif (!uPick.IsValid) continue;\r\n'
                b'\t\t\t\t\t\tif (!uPick.IsAlive) continue;\r\n'
                b'\t\t\t\t\t\tif (!.IsEnemy(uPick)) continue;\r\n'
                b'\t\t\t\t\t\tif (passPick == 0) if (lastTgt.IsValid) if (uPick == lastTgt) continue;\r\n'
                b'\t\t\t\t\t\ttgt = uPick.AsUnit;\r\n'
                b'\t\t\t\t\t\tbreak;\r\n'
                b'\t\t\t\t\t}\r\n'
                b'\t\t\t\t\tif (tgt.IsAlive) break;\r\n'
                b'\t\t\t\t}\r\n'
                b'\t\t\t\t// last resort: the engine picker (target just outside the scan radius)\r\n'
                b'\t\t\t\tif (!tgt.IsAlive) tgt = .GetBestCurseTarget.AsUnit;\r\n'
                b'\t\t\t\tif (!tgt.IsAlive) tgt = .BestTargetInSquadSight.AsUnit;\r\n'
                b'\t\t\t}\r\n'
            )),
        ],
    },
    {
        'name': 'DATA\\SUBAI\\SHAMAN_STAND_POSITION.VS',
        'group': 'priest',
        'action': 'replace',
        'orig_sha256': 'e1d801f26875165bbca73f1945a0e3bd939049f204c94883562c42a431353081',
        'sha256': '2a953cd5b10c263681035c5a62569e686813b17a224d842e9223e0371ec8e2e7',
        'size': 5819,
        'edits': [
            (13, 13, (
                b'Query qPick;\r\n'
                b'ObjList olPick;\r\n'
                b'Obj uPick;\r\n'
                b'Obj lastTgt;\r\n'
                b'int nPick, kPick, idxPick, startPick, passPick;\r\n'
            )),
            (21, 22, (
                b'bCanCurse = true; // was .HasSpecial(curse), which is false for the shaman -> never auto-cursed\r\n'
            )),
            (29, 30, (
                b'lastTgt = hInvalid;\r\n'
                b'// Pick a RANDOM enemy nearby.  Every caster used to lock onto the same\r\n'
                b'// "best" target, so a group of shamans all cursed one unit and wasted the\r\n'
                b'// rest.  A random start index (and skipping whatever we cursed last round)\r\n'
                b'// spreads the curses over the whole enemy squad.\r\n'
                b'tgt = hInvalid;\r\n'
                b'qPick = ObjsInRange(this, "Unit", .range + .sight);\r\n'
                b'olPick = qPick.GetObjList();\r\n'
                b'nPick = olPick.count;\r\n'
                b'startPick = 0;\r\n'
                b'if (nPick > 0) startPick = rand(nPick);\r\n'
                b'for (passPick = 0; passPick < 2; passPick += 1)\r\n'
                b'{\r\n'
                b'\tfor (kPick = 0; kPick < nPick; kPick += 1)\r\n'
                b'\t{\r\n'
                b'\t\tidxPick = startPick + kPick;\r\n'
                b'\t\tif (idxPick >= nPick) idxPick -= nPick;\r\n'
                b'\t\tuPick = olPick[idxPick];\r\n'
                b'\t\tif (!uPick.IsValid) continue;\r\n'
                b'\t\tif (!uPick.IsAlive) continue;\r\n'
                b'\t\tif (!.IsEnemy(uPick)) continue;\r\n'
                b'\t\tif (passPick == 0) if (lastTgt.IsValid) if (uPick == lastTgt) continue;\r\n'
                b'\t\ttgt = uPick.AsUnit;\r\n'
                b'\t\tbreak;\r\n'
                b'\t}\r\n'
                b'\tif (tgt.IsAlive) break;\r\n'
                b'}\r\n'
                b'// last resort: the engine picker (target just outside the scan radius)\r\n'
                b'if (!tgt.IsAlive) tgt = .GetBestCurseTarget.AsUnit;\r\n'
                b'if (!tgt.IsAlive) tgt = .BestTargetInSquadSight.AsUnit;\r\n'
            )),
            (59, 60, (
                b'\t\t\t// IsCursed() reads a different state field than Curse() writes on this\r\n'
                b'\t\t\t// build, so it can never be trusted here. Repeat casting is throttled by\r\n'
                b'\t\t\t// the stamina cost and the cast animation instead.\r\n'
            )),
            (86, 86, (
                b'\t\t\t\tlastTgt = tgt;\r\n'
                b'\t\t\t\ttgt = hInvalid; /// re-pick the target next round\r\n'
            )),
            (127, 128, (
                b'\t\t{\r\n'
                b'\t\t\t// Pick a RANDOM enemy nearby.  Every caster used to lock onto the same\r\n'
                b'\t\t\t// "best" target, so a group of shamans all cursed one unit and wasted the\r\n'
                b'\t\t\t// rest.  A random start index (and skipping whatever we cursed last round)\r\n'
                b'\t\t\t// spreads the curses over the whole enemy squad.\r\n'
                b'\t\t\ttgt = hInvalid;\r\n'
                b'\t\t\tqPick = ObjsInRange(this, "Unit", .range + .sight);\r\n'
                b'\t\t\tolPick = qPick.GetObjList();\r\n'
                b'\t\t\tnPick = olPick.count;\r\n'
                b'\t\t\tstartPick = 0;\r\n'
                b'\t\t\tif (nPick > 0) startPick = rand(nPick);\r\n'
                b'\t\t\tfor (passPick = 0; passPick < 2; passPick += 1)\r\n'
                b'\t\t\t{\r\n'
                b'\t\t\t\tfor (kPick = 0; kPick < nPick; kPick += 1)\r\n'
                b'\t\t\t\t{\r\n'
                b'\t\t\t\t\tidxPick = startPick + kPick;\r\n'
                b'\t\t\t\t\tif (idxPick >= nPick) idxPick -= nPick;\r\n'
                b'\t\t\t\t\tuPick = olPick[idxPick];\r\n'
                b'\t\t\t\t\tif (!uPick.IsValid) continue;\r\n'
                b'\t\t\t\t\tif (!uPick.IsAlive) continue;\r\n'
                b'\t\t\t\t\tif (!.IsEnemy(uPick)) continue;\r\n'
                b'\t\t\t\t\tif (passPick == 0) if (lastTgt.IsValid) if (uPick == lastTgt) continue;\r\n'
                b'\t\t\t\t\ttgt = uPick.AsUnit;\r\n'
                b'\t\t\t\t\tbreak;\r\n'
                b'\t\t\t\t}\r\n'
                b'\t\t\t\tif (tgt.IsAlive) break;\r\n'
                b'\t\t\t}\r\n'
                b'\t\t\t// last resort: the engine picker (target just outside the scan radius)\r\n'
                b'\t\t\tif (!tgt.IsAlive) tgt = .GetBestCurseTarget.AsUnit;\r\n'
                b'\t\t\tif (!tgt.IsAlive) tgt = .BestTargetInSquadSight.AsUnit;\r\n'
                b'\t\t}\r\n'
            )),
        ],
    },
    {
        'name': 'DATA\\SUBAI\\SHAMAN_ADVANCE.VS',
        'group': 'priest',
        'action': 'replace',
        'orig_sha256': '80e47b545d10b75bc3f1980c32dc18c8bf9d486f400861740a4dda3432494b98',
        'sha256': '400481b09b4beac9b33257473b1e267422806b73a03be0af4782a0bb88c64567',
        'size': 4817,
        'edits': [
            (5, 5, (
                b'Obj hInvalid;\r\n'
                b'Query qPick;\r\n'
                b'ObjList olPick;\r\n'
                b'Obj uPick;\r\n'
                b'Obj lastTgt;\r\n'
                b'int nPick, kPick, idxPick, startPick, passPick;\r\n'
            )),
            (11, 12, (
                b'// Pick a RANDOM enemy nearby.  Every caster used to lock onto the same\r\n'
                b'// "best" target, so a group of shamans all cursed one unit and wasted the\r\n'
                b'// rest.  A random start index (and skipping whatever we cursed last round)\r\n'
                b'// spreads the curses over the whole enemy squad.\r\n'
                b'tgt = hInvalid;\r\n'
                b'qPick = ObjsInRange(this, "Unit", .range + .sight);\r\n'
                b'olPick = qPick.GetObjList();\r\n'
                b'nPick = olPick.count;\r\n'
                b'startPick = 0;\r\n'
                b'if (nPick > 0) startPick = rand(nPick);\r\n'
                b'for (passPick = 0; passPick < 2; passPick += 1)\r\n'
                b'{\r\n'
                b'\tfor (kPick = 0; kPick < nPick; kPick += 1)\r\n'
                b'\t{\r\n'
                b'\t\tidxPick = startPick + kPick;\r\n'
                b'\t\tif (idxPick >= nPick) idxPick -= nPick;\r\n'
                b'\t\tuPick = olPick[idxPick];\r\n'
                b'\t\tif (!uPick.IsValid) continue;\r\n'
                b'\t\tif (!uPick.IsAlive) continue;\r\n'
                b'\t\tif (!.IsEnemy(uPick)) continue;\r\n'
                b'\t\ttgt = uPick.AsUnit;\r\n'
                b'\t\tbreak;\r\n'
                b'\t}\r\n'
                b'\tif (tgt.IsAlive) break;\r\n'
                b'}\r\n'
                b'// last resort: the engine picker (target just outside the scan radius)\r\n'
                b'if (!tgt.IsAlive) tgt = .GetBestCurseTarget.AsUnit;\r\n'
                b'if (!tgt.IsAlive) tgt = .BestTargetInSquadSight.AsUnit;\r\n'
            )),
            (15, 16, (
                b'\t\t// Pick a RANDOM enemy nearby.  Every caster used to lock onto the same\r\n'
                b'\t\t// "best" target, so a group of shamans all cursed one unit and wasted the\r\n'
                b'\t\t// rest.  A random start index (and skipping whatever we cursed last round)\r\n'
                b'\t\t// spreads the curses over the whole enemy squad.\r\n'
                b'\t\ttgt = hInvalid;\r\n'
                b'\t\tqPick = ObjsInRange(this, "Unit", .range + .sight);\r\n'
                b'\t\tolPick = qPick.GetObjList();\r\n'
                b'\t\tnPick = olPick.count;\r\n'
                b'\t\tstartPick = 0;\r\n'
                b'\t\tif (nPick > 0) startPick = rand(nPick);\r\n'
                b'\t\tfor (passPick = 0; passPick < 2; passPick += 1)\r\n'
                b'\t\t{\r\n'
                b'\t\t\tfor (kPick = 0; kPick < nPick; kPick += 1)\r\n'
                b'\t\t\t{\r\n'
                b'\t\t\t\tidxPick = startPick + kPick;\r\n'
                b'\t\t\t\tif (idxPick >= nPick) idxPick -= nPick;\r\n'
                b'\t\t\t\tuPick = olPick[idxPick];\r\n'
                b'\t\t\t\tif (!uPick.IsValid) continue;\r\n'
                b'\t\t\t\tif (!uPick.IsAlive) continue;\r\n'
                b'\t\t\t\tif (!.IsEnemy(uPick)) continue;\r\n'
                b'\t\t\t\ttgt = uPick.AsUnit;\r\n'
                b'\t\t\t\tbreak;\r\n'
                b'\t\t\t}\r\n'
                b'\t\t\tif (tgt.IsAlive) break;\r\n'
                b'\t\t}\r\n'
                b'\t\t// last resort: the engine picker (target just outside the scan radius)\r\n'
                b'\t\tif (!tgt.IsAlive) tgt = .GetBestCurseTarget.AsUnit;\r\n'
                b'\t\tif (!tgt.IsAlive) tgt = .BestTargetInSquadSight.AsUnit;\r\n'
            )),
            (22, 23, (
                b'\t// Pick a RANDOM enemy nearby.  Every caster used to lock onto the same\r\n'
                b'\t// "best" target, so a group of shamans all cursed one unit and wasted the\r\n'
                b'\t// rest.  A random start index (and skipping whatever we cursed last round)\r\n'
                b'\t// spreads the curses over the whole enemy squad.\r\n'
                b'\ttgt = hInvalid;\r\n'
                b'\tqPick = ObjsInRange(this, "Unit", .range + .sight);\r\n'
                b'\tolPick = qPick.GetObjList();\r\n'
                b'\tnPick = olPick.count;\r\n'
                b'\tstartPick = 0;\r\n'
                b'\tif (nPick > 0) startPick = rand(nPick);\r\n'
                b'\tfor (passPick = 0; passPick < 2; passPick += 1)\r\n'
                b'\t{\r\n'
                b'\t\tfor (kPick = 0; kPick < nPick; kPick += 1)\r\n'
                b'\t\t{\r\n'
                b'\t\t\tidxPick = startPick + kPick;\r\n'
                b'\t\t\tif (idxPick >= nPick) idxPick -= nPick;\r\n'
                b'\t\t\tuPick = olPick[idxPick];\r\n'
                b'\t\t\tif (!uPick.IsValid) continue;\r\n'
                b'\t\t\tif (!uPick.IsAlive) continue;\r\n'
                b'\t\t\tif (!.IsEnemy(uPick)) continue;\r\n'
                b'\t\t\ttgt = uPick.AsUnit;\r\n'
                b'\t\t\tbreak;\r\n'
                b'\t\t}\r\n'
                b'\t\tif (tgt.IsAlive) break;\r\n'
                b'\t}\r\n'
                b'\t// last resort: the engine picker (target just outside the scan radius)\r\n'
                b'\tif (!tgt.IsAlive) tgt = .GetBestCurseTarget.AsUnit;\r\n'
                b'\tif (!tgt.IsAlive) tgt = .BestTargetInSquadSight.AsUnit;\r\n'
            )),
            (26, 27, (
                b'\t\t// Pick a RANDOM enemy nearby.  Every caster used to lock onto the same\r\n'
                b'\t\t// "best" target, so a group of shamans all cursed one unit and wasted the\r\n'
                b'\t\t// rest.  A random start index (and skipping whatever we cursed last round)\r\n'
                b'\t\t// spreads the curses over the whole enemy squad.\r\n'
                b'\t\ttgt = hInvalid;\r\n'
                b'\t\tqPick = ObjsInRange(this, "Unit", .range + .sight);\r\n'
                b'\t\tolPick = qPick.GetObjList();\r\n'
                b'\t\tnPick = olPick.count;\r\n'
                b'\t\tstartPick = 0;\r\n'
                b'\t\tif (nPick > 0) startPick = rand(nPick);\r\n'
                b'\t\tfor (passPick = 0; passPick < 2; passPick += 1)\r\n'
                b'\t\t{\r\n'
                b'\t\t\tfor (kPick = 0; kPick < nPick; kPick += 1)\r\n'
                b'\t\t\t{\r\n'
                b'\t\t\t\tidxPick = startPick + kPick;\r\n'
                b'\t\t\t\tif (idxPick >= nPick) idxPick -= nPick;\r\n'
                b'\t\t\t\tuPick = olPick[idxPick];\r\n'
                b'\t\t\t\tif (!uPick.IsValid) continue;\r\n'
                b'\t\t\t\tif (!uPick.IsAlive) continue;\r\n'
                b'\t\t\t\tif (!.IsEnemy(uPick)) continue;\r\n'
                b'\t\t\t\ttgt = uPick.AsUnit;\r\n'
                b'\t\t\t\tbreak;\r\n'
                b'\t\t\t}\r\n'
                b'\t\t\tif (tgt.IsAlive) break;\r\n'
                b'\t\t}\r\n'
                b'\t\t// last resort: the engine picker (target just outside the scan radius)\r\n'
                b'\t\tif (!tgt.IsAlive) tgt = .GetBestCurseTarget.AsUnit;\r\n'
                b'\t\tif (!tgt.IsAlive) tgt = .BestTargetInSquadSight.AsUnit;\r\n'
            )),
        ],
    },
    {
        'name': 'DATA\\SUBAI\\EPRIEST_IDLE.VS',
        'group': 'priest',
        'action': 'replace',
        'orig_sha256': '78d24ce11f3e662b5ac4b45fb40d0f4b4ed658f1c1715172d7a0e04666c96be7',
        'sha256': '1d7f74718b9de75a3be1af661b70f92a8a8923a67e64c06c93f260e2bf91a63b',
        'size': 5670,
        'edits': [
            (96, 97, (
                b'\t\tif (.hero.IsValid)\r\n'
                b'\t\t{\r\n'
                b'\t\t\tif (tgt.DistTo(.hero) > .range + .sight) break;\r\n'
                b'\t\t}\r\n'
                b'\t\telse\r\n'
                b'\t\t{\r\n'
                b'\t\t\tif (tgt.DistTo(.pos) > .range + .sight) break;\r\n'
                b'\t\t}\r\n'
            )),
        ],
    },
    {
        'name': 'DATA\\CLASSES\\CSHAMAN.SC.XML',
        'group': 'priest',
        'action': 'replace',
        'orig_sha256': '5bde167b4602eb79b91c3bdb2d0a4bfbc10dd98007889d307525946d44017b85',
        'sha256': 'd96dfa7b835c07720af517d8ae3404d2e65c965ef0d51aa253668832dd90b66d',
        'size': 1507,
        'edits': [
            (21, 21, (
                b'\t<method sig="engage" vs="data/subai/curse_combat_engage.vs"/>\r\n'
                b'\t<method sig="attack" vs="data/subai/curse_combat_attack.vs"/>\r\n'
                b'\t<method sig="attack" vs="data/subai/shaman_advance.vs"/>\r\n'
            )),
        ],
    },
    {
        'name': 'DATA\\CLASSES\\TENCHANTRESS.SC.XML',
        'group': 'priest',
        'action': 'replace',
        'orig_sha256': 'aeb018f71d172bc73aa8269ab4fdb0a6237239af2dfce76bab9c1aaa02c5abf7',
        'sha256': 'f4f11c230538baf8bb8cc018b3efda6eb61ba7cd54142ccebc0e54c65de990dd',
        'size': 1683,
        'edits': [
            (21, 21, (
                b'\t<method sig="engage" vs="data/subai/curse_combat_engage.vs"/>\r\n'
                b'\t<method sig="attack" vs="data/subai/curse_combat_attack.vs"/>\r\n'
                b'\t<method sig="attack" vs="data/subai/shaman_advance.vs"/>\r\n'
            )),
        ],
    },
    {
        'name': 'DATA\\CLASSES\\EPRIEST.SC.XML',
        'group': 'priest',
        'action': 'replace',
        'orig_sha256': '2847ac05dbf46734badf4ff04d71df74c80d68f5332a627087e67eb9116caa77',
        'sha256': 'f0d47b5641b48170183d27a20ddb3c324a59ab17792b18114cb565c607963d6f',
        'size': 1559,
        'edits': [
            (20, 20, (
                b'\t<method sig="engage" vs="data/subai/cripple_combat_engage.vs"/>\r\n'
                b'\t<method sig="attack" vs="data/subai/cripple_combat_attack.vs"/>\r\n'
                b'\t<method sig="attack" vs="data/subai/epriest_advance.vs"/>\r\n'
            )),
        ],
    },
    {
        'name': 'DATA\\CLASSES\\BDRUID.SC.XML',
        'group': 'priest',
        'action': 'replace',
        'orig_sha256': 'cfa03ce81d1fd78e185e5864fe0fdc4dd3910ffc52bb543acf0b9cf28343b180',
        'sha256': '230126a7973830790b8065db1bd4435b0b85fc73c203376c449f4039ac844b6e',
        'size': 2002,
        'edits': [
            (6, 7, (
                b'\t<properties unit_specials="Cripple, Active"/>\r\n'
            )),
            (14, 15, (
                b'\t<!-- Idle / stand / advance share the Egyptian priest scripts: they already do the\r\n'
                b'\t     cripple + learn rotation and carry the Britain/Gaul/Germany "Ritual Chamber"\r\n'
                b'\t     gate, so the druid keeps auto-learning allies while also auto-crippling. -->\r\n'
                b'\t<method sig="stand_position"  vs="data/subai/epriest_stand_position.vs"/>\r\n'
            )),
            (16, 18, (
                b'\t<method sig="advance"         vs="data/subai/epriest_advance.vs"/>\r\n'
                b'\t<method sig="idle"            vs="data/subai/epriest_idle.vs"/>\r\n'
            )),
            (20, 22, (
                b'\t<method sig="cripple"         vs="data/subai/epriest_cripple.vs"/>\r\n'
                b'\t<method sig="engage"          vs="data/subai/cripple_combat_engage.vs"/>\r\n'
                b'\t<method sig="attack"          vs="data/subai/cripple_combat_attack.vs"/>\r\n'
                b'\t<method sig="attack"          vs="data/subai/epriest_advance.vs"/>\r\n'
            )),
            (27, 29, (
                b'\t<defaultcmd target="Military">\r\n'
                b'\t\t<cmd name="cripple"/>\r\n'
            )),
        ],
    },
    {
        'name': 'DATA\\COMMANDS\\DRUID.XML',
        'group': 'priest',
        'action': 'replace',
        'orig_sha256': 'af412bda9f8ed718026240622e64d199b43a6419c2ca9653b719959eb89e878c',
        'sha256': '57b34cc2c3fbea1293c62f57bbcf8392d68ac9b600720e2e793985987c2441e5',
        'size': 9158,
        'edits': [
            (251, 252, (
                b'\t<!-- BDruid no longer uses Invisibility: the skill was replaced by cripple.\r\n'
                b'\t     The command definition is kept for data consistency; no unit lists it now. -->\r\n'
            )),
            (284, 284, (
                b'\t<src obj="BDruid" sticky="yes"/>\r\n'
            )),
        ],
    },
    {
        'name': 'DATA\\RANDOMMAP\\PLACEOBJECTS.XML',
        'group': 'map',
        'action': 'replace',
        'orig_sha256': 'ef153e17c1b4333c51d607bd5da0ef0a5bda3151dd7b9ff6f4f75cc68074bbed',
        'sha256': '41c9a786e964b22cb07a19b6e02f4cc71bfaaf3e54747950a19eaedc278840fa',
        'size': 65465,
        'edits': [
            (6, 6, (
                b'\r\n'
                b'\t- \xe5\xb7\xb2\xe7\xa6\x81\xe7\x94\xa8\xe9\x9a\x8f\xe6\x9c\xba\xe5\x9c\xb0\xe5\x9b\xbe\xe6\xb4\x9e\xe7\xa9\xb4(Cave)\xef\xbc\x9a\xe8\xbf\x99\xe4\xb8\xa4\xe7\xbb\x84\xe6\x9d\xa1\xe7\x9b\xae\xe5\x8e\x9f\xe5\x9c\xa8 mapsize=16384 / 32768 \xe4\xb8\xa4\xe4\xb8\xaa\xe5\x9d\x97\xe9\x87\x8c\xef\xbc\x8c\r\n'
                b'\t  \xe4\xb8\xad\xe5\x9e\x8b\xe5\x9b\xbe 1-2 + 0-1 \xe5\xba\xa7\xe3\x80\x81\xe5\xa4\xa7\xe5\x9e\x8b\xe5\x9b\xbe 1-4 + 2-4 \xe5\xba\xa7\xe3\x80\x82\xe8\xa6\x81\xe6\x81\xa2\xe5\xa4\x8d\xef\xbc\x8c\xe6\x8a\x8a\xe5\xae\x83\xe4\xbb\xac\xe5\x8a\xa0\xe5\x9b\x9e\xe5\xaf\xb9\xe5\xba\x94\xe5\x9d\x97\xe5\x8d\xb3\xe5\x8f\xaf\xef\xbc\x9a\r\n'
                b'\t    <ifdef id="teleports">   <GameObj class="Teleport_1"    min="1" max="2" inf-max="10" inf="43" fade="3"/> </ifdef>\r\n'
                b'\t    <ifdef id="teleports">   <GameObj class="Teleport_2"    min="0" max="1" inf-max="10" inf="43" fade="3"/> </ifdef>\r\n'
                b'\t    <ifdef id="teleports">   <GameObj class="Teleport_1"    min="1" max= "4" inf-max="18" inf="30" fade="2"/> </ifdef>\r\n'
                b'\t    <ifdef id="teleports">   <GameObj class="Teleport_2"    min="2" max= "4" inf-max="18" inf="30" fade="2"/> </ifdef>\r\n'
            )),
            (470, 472, (
                b''
            )),
            (1300, 1302, (
                b''
            )),
        ],
    },
]
