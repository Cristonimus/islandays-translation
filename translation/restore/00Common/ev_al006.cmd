; ＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊
; 『IslandDays』（復元：カットされた死亡イベント。音声は本編のデータに残っていた収録分）
; ev_al006　可憐死亡
; ＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊

; 背景：海岸
setbg bg013,fade,1,30

; テキストウインドウ表示
texton

; SE：波の音　ザーッザーッ（ループあり）
playse se029

; キャラ　言葉
; キャラ：桂言葉・笑い
setchr 1,ch07_01,1,0,0,10

; ☆言葉
setname 8
playvoice al_0397
settext 1
bwait

; SE：砂地を歩く（一人）ザッ ザッ ザッ（誠は常にこちらを使用）
playse se015

; ☆言葉
setname 8
playvoice al_0401
settext 2
bwait

;音楽停止
stopsound

; 以下分岐
; 分岐０１　言葉
if kt03 > 79
	jump ev_al006_01
endif
; 分岐０２　世界
if sk03 > 79
	jump ev_al006_02
endif
; 分岐０３　光
if hk03 > 79
	jump ev_al006_03
endif
; 分岐０４　愛
	jump ev_al006_04


; ●分岐０１　言葉
*ev_al006_01

; キャラ：桂言葉・驚き
setchr 1,ch07_05,1,0,0,10


; BGM：ADVテーマ（バッド）
playbgm bgm12

; キャラ移動
movchr 1,1,2,20

; キャラ　世界
; キャラ：西園寺世界・怒り
setchr 1,ch02_07,2,1,0,30


; ☆世界
setname 3
playvoice al_0418
settext 4
bwait

; ☆言葉
setname 8
playvoice al_0420
settext 5
bwait

;音楽停止
stopsound

wait 30

; SE：刺突音
playse se055(数種類からランダム再生）

;画面遷移

; キャラ消去
delchr 2,1,10,2,10

; 名前欄消去
delname

; テキストクリア
textclear

; テキストウインドウ消去
textoff

; 背景　赤
setbg bg001,fade,1,30

wait 60


; ★パラメータ変動
sub kt03,50
if kt03 < 0
	var kt03 = 0
endif

; 殺害者フラグ
var fl583 = 1

; イベント終了
jump ev_al006_05

; ●分岐０２　世界
*ev_al006_02

; キャラ：桂言葉・驚き
setchr 1,ch07_05,1,0,0,10


; BGM：ADVテーマ（バッド）
playbgm bgm12


; キャラ移動
movchr 1,1,1,20

; キャラ　乙女
; キャラ：加藤乙女・真顔
setchr 1,ch01_02,2,2,0,30

; ☆乙女
setname 2
playvoice al_0429
settext 7
bwait

; キャラ：桂言葉・真顔
setchr 1,ch07_05,1,1,0,10

; ☆言葉
setname 8
playvoice al_0431
settext 8
bwait

;音楽停止
stopsound

wait 30

; SE：刺突音
playse se055(数種類からランダム再生）

;画面遷移

; キャラ消去
delchr 2,1,10,2,10

; 名前欄消去
delname

; テキストクリア
textclear

; テキストウインドウ消去
textoff

; 背景　赤
setbg bg001,fade,1,30

wait 60


; ★パラメータ変動
sub sk03,50
if sk03 < 0
	var sk03 = 0
endif

; 殺害者フラグ
var fl582 = 1

; イベント終了
jump ev_al006_05



; ●分岐０３　光
*ev_al006_03

; キャラ：桂言葉・驚き
setchr 1,ch07_05,1,0,0,10

; BGM：ADVテーマ（バッド）
playbgm bgm12

; キャラ移動
movchr 1,1,1,20

; キャラ　光
; キャラ：黒田光・真顔
setchr 1,ch06_07,2,2,0,30

; ☆光
setname 7
playvoice al_0440
settext 10
bwait

; ☆言葉
setname 8
playvoice al_0442
settext 11
bwait

;音楽停止
stopsound

wait 30

; SE：刺突音
playse se055(数種類からランダム再生）

;画面遷移

; キャラ消去
delchr 2,1,10,2,10

; 名前欄消去
delname

; テキストクリア
textclear

; テキストウインドウ消去
textoff

; 背景　赤
setbg bg001,fade,1,30

wait 60

; ★パラメータ変動
sub hk03,50
if hk03 < 0
	var hk03 = 0
endif

; 殺害者フラグ
var fl587 = 1

; イベント終了
jump ev_al006_05

; ●分岐０４　愛
*ev_al006_04


; キャラ：桂言葉・驚き
setchr 1,ch07_05,1,0,0,10


; BGM：ADVテーマ（バッド）
playbgm bgm12

; キャラ移動
movchr 1,1,1,20

; キャラ　愛
; キャラ：山県愛・真顔
setchr 1,ch08_07,2,2,0,30

; 愛
setname 9
playvoice al_0451
settext 13
bwait

; キャラ：桂言葉・真顔
setchr 1,ch07_07,1,1,0,10

; ☆言葉
setname 8
playvoice al_0453
settext 14
bwait

;音楽停止
stopsound

wait 30

; SE：刺突音
playse se055(数種類からランダム再生）

;画面遷移

; キャラ消去
delchr 2,1,10,2,10

; 名前欄消去
delname

; テキストクリア
textclear

; テキストウインドウ消去
textoff

; 背景　赤
setbg bg001,fade,1,30

wait 60



; ★パラメータ変動
sub ai03,50
if ai03 < 0
	var ai03 = 0
endif

; 殺害者フラグ
var fl589 = 1

; ★復元：愛が可憐を殺した
var fl901 = 1

; ここから愛修羅場イベント１＊＊＊＊＊＊＊＊

; 背景　黒
setbg bg000,fade,1,10

; 時間待ち
wait 10

; 背景　コテージ・内部
setbg bg043,fade,1,30

; テキストウインドウ表示
texton


; BGM：ADVテーマ（シリアス）
playbgm bgm06

; キャラ：伊藤誠・困り
setchr 1,ch00_06,1,0,0,10

; ☆誠
setname 1
settext 16
bwait

; ☆誠
setname 1
settext 17
bwait



;画面遷移

; キャラ消去
delchr 1,1,10

; 名前欄消去
delname

; テキストクリア
textclear

; テキストウインドウ消去
textoff

; 背景：ブラック
setbg bg000,wipe,1,30

; 時間待ち
wait 30

; 背景　泉
setbg bg073,fade,1,30

; テキストウインドウ表示
texton

; キャラ：伊藤誠・真面目
setchr 1,ch00_07,1,1,0,10

; SE：水音　ジョロジョロ
playse se028

; ☆誠
setname 1
settext 18
bwait

; ☆誠
setname 1
settext 19
bwait

; キャラ：山県愛・怒り
setchr 1,ch08_02,2,2,0,10

; ☆愛
setname 9
playvoice ai_0010
settext 20
bwait

; キャラ：伊藤誠・通常
setchr 1,ch00_00,1,1,0,10

; ☆誠
setname 1
settext 21
bwait

; ※セリフ削除
; ☆愛
; setname 9
; playvoice ai_0014
; settext 22
; bwait

; ※セリフ削除
; ☆誠
; setname 1
; settext 23
; bwait



;画面遷移

; キャラ消去
delchr 2,1,10,2,10

; 名前欄消去
delname

; テキストクリア
textclear

; テキストウインドウ消去
textoff

; 背景：ブラック
setbg bg000,wipe,1,30

; 時間待ち
wait 30

;アイテム入手・イベントシーンの前
stopskip

; 背景　２４ｅｖｔ＿ａｉ（泉で体を洗った後の愛と出くわす）
setbg cg240,fade,1,30

; ギャラリーアンロック
var sf124 = 1

; テキストウインドウ表示
texton

; ☆愛
setname 9
playvoice ai_0020
settext 24
bwait

; ☆誠
setname 1
settext 25
bwait

; ☆愛
setname 9
playvoice ai_0024
settext 26
bwait


; 名前欄消去
delname

; テキストクリア
textclear

; テキストウインドウ消去
textoff

;アイテム入手・イベントシーンの前
stopskip

; 背景　２４ｅｖｔ＿ａｉ（泉で体を洗った後の愛と出くわす）
setbg cg241,fade,1,60

wait 60
; テキストウインドウ表示
texton


; ☆誠
setname 1
settext 27
bwait

; ☆愛
setname 9
playvoice ai_0028
settext 28
bwait

; ☆誠
setname 1
settext 29
bwait

; ☆愛
setname 9
playvoice ai_0032
settext 30
bwait

; ☆誠
setname 1
settext 31
bwait

; ☆愛
setname 9
playvoice ai_0036
settext 32
bwait

; ☆誠
setname 1
settext 33
bwait

;音楽停止
stopsound

wait 30

; ☆愛
setname 9
playvoice ai_0040
settext 34
bwait

; ☆誠
setname 1
settext 35
bwait

; ●分岐０２　可憐死亡	ev_al006　を経由

; ☆愛
setname 9
playvoice ai_0095
settext 37
bwait

; ☆誠
setname 1
settext 38
bwait

; ●合流０１

; ☆愛
setname 9
playvoice ai_0103
settext 40
bwait

; ☆誠
setname 1
settext 41
bwait

; ☆愛
setname 9
playvoice ai_0107
settext 42
bwait

; SE：砂地を歩く（一人）ザッ ザッ ザッ（誠は常にこちらを使用）
playse se015

wait 30


; 名前欄消去
delname

; テキストクリア
textclear

; テキストウインドウ消去
textoff

; 背景　黒
setbg bg000,fade,1,30

; テキストウインドウ表示
texton

; ☆愛
setname 9
playvoice ai_0111
settext 43
bwait

; ここまで愛修羅場イベント１＊＊＊＊＊＊＊＊

; イベント終了
*ev_al006_05

; ここから終了処理＊＊＊＊＊＊＊＊＊＊＊

; キャラ消去
delchr 2,1,10,2,10

; 名前欄消去
delname

; テキストウインドウ消去
textoff

; 背景：ブラック
setbg bg000,fade,1,30

; ★パラメータ変動
var kr01 = 0
var kr02 = 0
var kr03 = 0

; 既読フラグ
var fl406 = 1

; BGM停止
stopsound

; イベント終了
end
