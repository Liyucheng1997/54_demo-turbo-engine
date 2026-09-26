# 旁白脚本：每个场景一段配音 + 章节标签
SCENES = [
    dict(id="s1_title", tag="",               kind="gen",
         text="一台发动机，是怎样把燃油变成速度的？"),
    dict(id="s2_single", tag="① 四冲程循环",   kind="legacy",
         text="秘密就藏在气缸里的四冲程循环：进气、压缩、做功、排气。"),
    dict(id="s3_cycle", tag="① 四冲程循环",    kind="gen",
         text="活塞下行吸入空气，上行把它压缩；火花塞点火，燃烧膨胀猛推活塞；最后，废气被排出气缸。"),
    dict(id="s4_v8", tag="② 法拉利 F154 V8",  kind="engine",
         text="这是法拉利F154双涡轮V8。八个气缸按一八三六四五二七的顺序接力，曲轴每转九十度，就有一缸点火。"),
    dict(id="s5_crank", tag="③ 曲柄连杆",      kind="engine",
         text="活塞通过连杆推动平面曲轴，把往复直线运动，变成连续的旋转。"),
    dict(id="s6_turbo", tag="④ 涡轮增压",      kind="engine",
         text="排出的废气也不浪费：它冲击涡轮，带动压气机，把更多空气压进气缸。"),
    dict(id="s7_drive", tag="⑤ 动力传递",      kind="engine",
         text="最后，动力经过飞轮、双离合、变速箱和差速器，送到车轮。"),
    dict(id="s8_outro", tag="",               kind="gen",
         text="燃油的化学能，就这样变成了飞驰的速度。"),
]
VOICE = "zh-CN-YunxiNeural"
RATE = "+12%"
