# English replacements for image-based UI text. Rendered by tools/imagegen.py into translation/images/.
# kind: label (default) | segments | region   (see tools/imagegen.py)
FONT_BOLD = '/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc'


def L(arc, tex, text, **kw):
    return dict(arc=arc, tex=tex, text=text, **kw)


JOBS = [
    # title screen
    L('title', 'newgame', 'New Game', size=12.5, align='right'),
    L('title', 'continu', 'Continue', size=12.5, align='right'),
    L('title', 'omake', 'Extras', size=12.5, align='right'),
    L('title', 'option', 'Options', size=12.5, align='right'),
    # options
    L('option', 'bgm', 'Music Volume', size=12.5),
    L('option', 'se', 'SE Volume', size=12.5),
    L('option', 'voice', 'Voice Volume', size=12.5),
    L('option', 'speed_0', 'Text Speed', size=12.5),
    L('option', 'sakujyo', 'Delete Play Data', size=12.5),
    L('option', 'syokika', 'Erase All Data', size=12.5),
    L('option', 'o_back', 'Back', size=12.5),
    L('option', 'yes', 'Yes', size=12.5),
    L('option', 'no', 'No', size=12.5),
    # word strips: the game shows one equal-width slot at a time, so each word must stay in its slot
    dict(arc='option', tex='set', kind='segments', texts=['High', 'Mid', 'Low', None], slots=4),
    dict(arc='option', tex='speed_1', kind='segments', texts=['Slow', 'Normal', 'Fast'], slots=3),
    # extras
    L('omake', 'gallery', 'Gallery', size=12.5),
    L('omake', 'freebattle', 'Free Battle', size=12.5),
    L('omake', 'endlist', 'Ending List', size=12.5),
    L('omake', 'omake_back', 'Back', size=12.5),
    L('omake', 'score', 'Score:', size=12.5),
    # save / load
    L('save_load', 'data', 'Data'),
    *[L('save_load', f'data{i}', f'Data {i}') for i in range(1, 9)],
    L('save_load', 's_food', 'Food:'),
    L('save_load', 's_yes', 'Yes'),
    L('save_load', 's_no', 'No'),
    # battle preparation / pause
    L('battle_jyunbi', 'b_start', 'Start Battle'),
    L('battle_jyunbi', 'map_i', 'Map View'),
    L('battle_jyunbi', 'save', 'Save'),
    L('battle_jyunbi', 'wave_n', 'Waves:'),
    L('battle_jyunbi', 'back', 'Back'),
    L('battle_jyunbi', 'jyoho', 'Info'),
    L('battle_pause', 'modoru', 'Back to Title', size=13),
    L('battle_pause', 'retry', 'Retry', size=13),
    L('battle_pause', 'saikai', 'Resume', size=13),
    L('battle_pause', 'skip', 'Skip Battle', size=13),
    # battle HUD
    L('battle_low_1', 'syokuryo', 'Food', stroke=2),
    L('battle_low_1', 'enemy', 'Foes:', stroke=2),
    L('battle_low_1', 'wave', 'Wave:'),
    L('battle_low_1', 'auto2b', 'Auto Mode'),
    L('battle_low_2', 'attack', 'Attack:', stroke=2),
    L('battle_low_2', 'hani', 'Range:', stroke=2),
    L('battle_low_2', 'katuyaku', 'Merit:', stroke=2),
    L('battle_low_2', 'special', 'Special:', stroke=2),
    L('battle_low_2', 'speed', 'Speed:', stroke=2),
    L('battle_low_2', 'weapon', 'Weapon:', stroke=2),
    L('battle_low_2', 'waza', 'Skill:', stroke=2),
    # character info
    L('info', 'info_aijyo', 'Love:', stroke=2),
    L('info', 'info_attck', 'Attack:', stroke=2),
    L('info', 'info_fuman', 'Upset:', stroke=2),
    L('info', 'info_hani', 'Range:', stroke=2),
    L('info', 'info_lank', 'Rank:', stroke=2),
    L('info', 'info_physical', 'HP:', stroke=2),
    L('info', 'info_shinrai', 'Trust:', stroke=2),
    L('info', 'info_speed', 'Speed:', stroke=2),
    L('info', 'info_tokusei', 'Trait:', stroke=2),
    L('info', 'info_weapon', 'Weapon:', stroke=2),
    L('info', 'info_waza', 'Skill:', stroke=2),
    # battle results
    L('result_up', 'u_syokuryo', 'Food Stolen', stroke=2),
    L('result_up', 'katuyaku', 'Merit', stroke=2),
    L('result_up', 's_bp', 'BP Used', stroke=2),
    L('result_up', 'score', 'Score', stroke=2),
    L('save_load', 's_day', 'Day', align='left'),
    # character name strips (9 equal slots, same order as the original)
    *[dict(arc=a, tex=t, kind='segments', slots=9, scale=sc,
           texts=['Makoto', 'Sekai', 'Kotonoha', 'Kokoro', 'Setsuna',
                  'Otome', 'Hikari', 'Karen', 'Ai'])
      for a, t, sc in (('battle_low_2', 'l_name', 0.75), ('info', 'info_l_name', 0.75),
                       ('result_mvp', 'l_name', 0.75), ('result_up', 's_name', 0.9))],
    # composites: keep the button glyphs/art, replace only the words
    dict(arc='battle_low_1', tex='auto1b', kind='region', boxes=[
        dict(rect=(18, 0, 92, 16), clear='transparent', text='Backlog', align='left', outline=(30, 15, 80)),
        dict(rect=(110, 0, 154, 16), clear='transparent', text='Auto', align='left', outline=(30, 15, 80))]),
    dict(arc='guide', tex='guide', kind='region', boxes=[
        dict(rect=(24, 2, 70, 18), clear='inpaint', hi=215, lo=40, text='Save', outline=(20, 60, 140)),
        dict(rect=(92, 2, 124, 18), clear='inpaint', hi=215, lo=40, text='Info', outline=(20, 60, 140))]),
    *[dict(arc=a, tex='return', kind='region', boxes=[
        dict(rect=(18, 2, 46, 18), clear='inpaint', hi=215, lo=40, text='Back', outline=(20, 60, 140))])
      for a in ('window', 'battle_window')],
    dict(arc='info', tex='info_kirikae', kind='region', boxes=[
        dict(rect=(15, 0, 72, 18), clear='transparent', text='Switch', align='left',
             fill=(240, 240, 230), outline=(100, 35, 10), stroke=2)]),
    dict(arc='battle_com_menu', tex='command_menu', kind='region', boxes=[
        dict(rect=(44 * i + 1, 16, 44 * i + 43, 52), clear='inpaint', hi=225, lo=60, text=t, size=11,
             outline=(50, 50, 60), font=FONT_BOLD)
        for i, t in enumerate(['Level\nUp', 'Change\nWeapon', 'Special', 'Retreat'] * 2)]),
]


# ---- tutorial tips (tips00-tips16): title + body lines (body starts where the Japanese did)
def T(i, title, body, **kw):
    kw.setdefault('y0', 60 if i <= 6 else 70)
    kw.setdefault('x0', 45 if i <= 6 else 62)
    return dict(arc=f'tips{i:02d}', tex=f'tips{i:02d}', kind='tip', title=title, body=body, **kw)


A = 'Ⓐ'  # circled A button
TIPS = [
    T(0, 'Game Rules', 'Place units to fight off enemies\ninvading along the path.\n\nEnemies that get past steal food.\nYou lose if your food reaches 0.\n\nIf you still have food\nwhen the last wave ends,\nyou clear the stage.', pics=[(220, 158, 370, 202)]),
    T(1, 'Placing Units', f'Select an empty tile and press {A}\nto place a unit.\n\nPlacing a unit costs\n30 HP and 50 BP.\n\nPlaced units automatically\nattack nearby enemies.', pics=[(250, 118, 370, 200)]),
    T(2, 'Level Up', f'Leveling up makes a unit stronger.\n\nSelect a unit, press {A} to open\nthe command menu, then\nchoose "Level Up".\n\nUnits can reach level 4.\n\nLeveling up costs BP.', pics=[(243, 98, 368, 187)]),
    T(3, 'Weapon Change', f'Changing weapons lets a unit\nequip a stronger weapon.\n\nSelect a unit, press {A} to open\nthe command menu, then choose\n"Change Weapon".\nChanging weapons costs BP.\n\nChanging weapons resets the level to 0.', pics=[(252, 98, 368, 182)]),
    T(4, 'Weapon Types', 'There are 13 weapons in all,\neach with its own strengths.\nWeapons are found in story scenes.\nExplore the island with different\ngirls to collect them all.', pics=[(300, 30, 375, 205), (25, 168, 380, 212)]),
    T(5, 'Special Moves', f'A special move is an ability unique\nto each of your units.\n\nSelect a unit, press {A} to open\nthe command menu, then\nchoose "Special" to use it.\n\nSpecial moves use up the special gauge.', pics=[(252, 93, 368, 177)]),
    T(6, 'Retreat', f'Removes a unit from the map.\nHandy for repositioning units.\n\nSelect a unit, press {A} to open\nthe command menu, then\nchoose "Retreat".\n\nSpent BP and HP are not refunded.', pics=[(250, 98, 368, 182)]),
]
ENEMIES = [  # (tip no, name, HP, speed, defense, trait)
    (7, 'Rat', 'Low', 'Fast', 'Fairly low', 'Pauses briefly when turning.\n         Unaffected by "Slow".'),
    (8, 'Snake', 'Fairly low', 'Fairly slow', 'Fairly high', 'Unaffected by "Burn" and "Slow".'),
    (9, 'Dog', 'Fairly low', 'Fairly slow', 'Fairly low', 'Speeds up for a while when hit.'),
    (10, 'Monkey', 'Fairly high', 'Fairly slow', 'Fairly low', "None.\n         Steals lots of food,\n         so don't let it past!"),
    (11, 'Crow', 'Low', 'Fairly fast', 'Low', 'Flies over the map.\n         Use "Anti-air" weapons on it.'),
    (12, 'Mole', 'Fairly low', 'Slow', 'Low', "Can't be hit while burrowing.\n         Strike when it pops up."),
    (13, 'Boar', 'Fairly high', 'Fast', 'Fairly high', 'Pauses briefly when turning.'),
    (14, 'Wildcat', 'Fairly low', 'Fairly fast', 'Low', 'Speeds up for a while when hit.\n         It is very quick, so watch out.'),
    (15, 'Monitor Lizard', 'High', 'Slow', 'High', 'Unaffected by "Burn".'),
    (16, 'Bear', 'Very high', 'Slow', 'Fairly high', 'Slightly slows the attacks\n         of nearby characters.'),
]
for i, n, hp, sp, df, tr in ENEMIES:
    TIPS.append(T(i, f'Enemy: {n}', f'HP: {hp}\n\nSpeed: {sp}\n\nDefense: {df}\n\nTrait: {tr}', pics=[(195, 60, 350, 128)]))
JOBS += TIPS
