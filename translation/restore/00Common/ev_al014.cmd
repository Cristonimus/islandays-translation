; ＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊
; 『IslandDays』（復元：カットされた失踪イベント。報告役の音声は本編のデータに残っていた収録分）
; ev_al014　可憐失踪
; ＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊＊

; BGM：ADVテーマ（バッド）
playbgm bgm12


; 背景：コテージ内
setbg bg04,fade,1,30

; テキストウインドウ表示
texton

; キャラ：伊藤誠・困り
setchr 1,ch00_06,1,0,0,10


; ☆誠
setname 1
settext 1
bwait

settext 2
bwait

settext 3
bwait

settext 4
bwait

; キャラ：伊藤誠・通常
setchr 1,ch00_00,1,0,0,10

settext 5
bwait

; SE：堅い床を走る（一人）カッカッカッ
playse se013

wait 30

; キャラ移動
movchr 1,1,1,20

; キャラ　刹那
; キャラ：清浦刹那・通常
setchr 1,ch08_00,2,2,0,10

; ☆刹那
setname 9
playvoice al_1054
settext 6
bwait

; ☆誠
setname 1
settext 7
bwait

; キャラ：清浦刹那・真顔
setchr 1,ch08_07,2,2,0,10

; ☆刹那
setname 9
playvoice al_1058
settext 8
bwait

; ☆誠
setname 1
settext 9
bwait

; ☆刹那
setname 9
playvoice al_1062
settext 10
bwait

; キャラ：伊藤誠・真顔
setchr 1,ch00_07,1,1,0,10

; ☆誠
setname 1
settext 11
bwait

; キャラ：清浦刹那・困り
setchr 1,ch08_06,2,2,0,10

; ☆刹那
setname 9
playvoice al_1066
settext 12
bwait

; ☆誠
setname 1
settext 13
bwait

; ☆刹那
setname 9
playvoice al_1070
settext 14
bwait

; ☆誠
setname 1
settext 15
bwait

; キャラ：清浦刹那・怒り
setchr 1,ch08_06,2,2,0,10

; ☆刹那
setname 9
playvoice al_1074
settext 16
bwait

; キャラ：伊藤誠・特殊１（ダメージ）
setchr 1,ch00_09,1,1,0,10

; ☆誠
setname 1
settext 17
bwait


;画面遷移

;※以下ず～っと黒背景ですが、演出のため背景を切り替えています。

; キャラ消去
delchr 2,1,10,2,10

; 名前欄消去
delname

; テキストクリア
textclear

; テキストウインドウ消去
textoff

; 背景：ブラック
setbg bg000,fade,1,30

; テキストウインドウ表示
texton


; ☆誠
setname 1
settext 18
bwait

; 以下、分岐
; フラグ　ボート修理（１）がある
; 分岐０１　ある

; 分岐０２　ない
if fl530 = 0
	jump ev_al014_01
endif

; ●分岐０１　ある

; 名前欄消去
delname

; テキストクリア
textclear

; テキストウインドウ消去
textoff

;海岸（日中晴れ）,フェード,右,30
setbg bg010,fade,1,30

; テキストウインドウ表示
texton


; ☆誠
setname 1
settext 20
bwait

settext 21
bwait

; 合流０１へ
jump ev_al014_02

; ●分岐０２　ない
*ev_al014_01

; 名前欄消去
delname

; テキストクリア
textclear

; テキストウインドウ消去
textoff

;海岸（日中晴れ）,フェード,右,30
setbg bg010,fade,1,30

; テキストウインドウ表示
texton


; ☆誠
setname 1
settext 23
bwait


; 名前欄消去
delname

; テキストクリア
textclear

; テキストウインドウ消去
textoff

;島の遠景
setbg cg990,fade,1,30

; テキストウインドウ表示
texton


;字数オーバー
settext 24
bwait

settext 25
bwait

settext 26
bwait

settext 27
bwait

; 合流０１へ

; ●合流０１
*ev_al014_02

; 名前欄消去
delname

; テキストクリア
textclear

; テキストウインドウ消去
textoff

;密林（日中晴れ）,フェード,右,30
setbg bg090,fade,1,30

; テキストウインドウ表示
texton


; ☆誠
setname 1
settext 29
bwait

settext 30
bwait

settext 31
bwait


; 名前欄消去
delname

; テキストクリア
textclear

; テキストウインドウ消去
textoff

; 背景：ブラック
setbg bg000,fade,1,30

; テキストウインドウ表示
texton


settext 32
bwait

settext 33
bwait

wait 45

settext 34
bwait

; イベント終了

; ここから終了処理＊＊＊＊＊＊＊＊＊＊＊

; 名前欄消去
delname

; テキストウインドウ消去
textoff

; 背景：ブラック
setbg bg000,fade,1,30

; 既読フラグ
var fl414 = 1

; BGM停止
stopsound

; イベント終了
end
