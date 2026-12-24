# 직접 빌드하기

## 준비물
- 원본 ROM `Kunitori Zunou Battle - Nobunaga no Yabou (Japan).nds` (README의 해시와 일치), 작업 폴더 루트에
- Python 3.12 이상, `pip install ndspy pillow numpy scipy opencv-python keystone-engine capstone` (검수용 `py-desmume`)
- 글꼴: `docs/FONT_CREDITS.md` 참고
- 번역 대본 `work/tr/*.txt` (저장소 미포함)

## 순서
1. `tools/` 의 파일을 작업 폴더의 `work/` 로 복사합니다. 스크립트는 작업 폴더 루트에서 실행합니다.
2. ROM에서 `media_m/res.bin` 을 꺼내 `work/res.bin` 으로 둡니다.
3. 빌드: `python work/build.py` → `Kunitori Zunou Battle - Nobunaga no Yabou (Korean).nds`
4. xdelta: `xdelta3 -e -0 -S none -s "...(Japan).nds" "...(Korean).nds" Kunitori_Zunou_Battle_NDS_KO_v1.0.xdelta`

## 검수 도구
- `emu.py`, `go.py`, `bot.py` — py-desmume 헤드리스 조작(버튼·터치·화면 저장·상태저장, 스테이지 자동 진행)
- `unlock.py`, `win.py` — 검수용 메모리 치트(전 스테이지 열기, 승리 조건 비우기)
- `survey.py`, `zoom.py`, `low.py` — 그림 조사와 화면 모아 보기
- `lint.py` — 번역문 길이와 제어 코드 검사
