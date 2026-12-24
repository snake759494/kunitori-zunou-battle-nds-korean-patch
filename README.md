# 쿠니토리 두뇌싸움 노부나가의 야망 (NDS) 비공식 한글패치

NDS 일본판 **国盗り頭脳バトル 信長の野望 (쿠니토리 두뇌싸움 노부나가의 야망, YNVJ)** 비공식 한국어 패치입니다. 이 저장소에는 제작 도구와 기술 문서만 있고, 패치 파일(xdelta)은 [Releases](../../releases)에서 받을 수 있습니다. 게임 원본·일본어 원문·번역 대본은 포함하지 않습니다.

![타이틀](docs/images/01_title.png)

## 게임 소개

『쿠니토리 두뇌싸움 노부나가의 야망』은 코에이가 2008년에 발매한 닌텐도 DS용 보드게임풍 전략 게임입니다. 무장 말을 움직여 성과 마을 칸을 차지하고, 병과 상성과 특기, 비책을 써서 적과 겨룹니다. 오다 노부나가·다케다 신겐·우에스기 겐신·다테 마사무네의 시나리오와, 네 세력이 겨루는 「전란」 모드가 있습니다.

## 적용 방법
1. 아래 해시와 일치하는 **원본 ROM** `Kunitori Zunou Battle - Nobunaga no Yabou (Japan).nds` 를 준비합니다.
   - PowerShell: `Get-FileHash -Algorithm MD5 -LiteralPath '.\Kunitori Zunou Battle - Nobunaga no Yabou (Japan).nds'`
2. xdeltaUI 같은 도구로 xdelta를 적용합니다. (Patch = xdelta, Source File = 원본 ROM, Output File = 새 파일명)
   - 명령줄:
     ```
     xdelta3 -d -s "Kunitori Zunou Battle - Nobunaga no Yabou (Japan).nds" Kunitori_Zunou_Battle_NDS_KO_v1.0.xdelta "Kunitori Zunou Battle - Nobunaga no Yabou (Korean).nds"
     ```
3. 만들어진 ROM을 melonDS·DeSmuME 등 NDS 에뮬레이터나 플래시 카트에서 실행합니다.

| 항목 | 값 |
| --- | --- |
| 원본 ROM 크기 | 33,554,432 바이트 |
| 원본 ROM MD5 | `5c2ed08d815e02de208f50758d92d975` |
| 원본 ROM SHA-1 | `49688a085a0c1591b3c650ee65e7b6dcd122016e` |
| xdelta 크기 | 1,339,070 바이트 |
| xdelta SHA-256 | `aa4c84129b4934d0512f051bc5a819d8b6623a72515f72411e924e3b51036b84` |
| 결과 ROM 크기 | 30,710,312 바이트 |
| 결과 ROM MD5 | `4335663984d3822bab52f113b4a30e90` |
| 결과 ROM SHA-256 | `1c97417532053adc5797ff67aeebc266ff0fef29d0186814465f9b3dc72951ae` |

## 주의
- 원본에서 만든 **상태저장(세이브 스테이트)** 은 불러오지 마세요. 글자가 깨집니다.
- 결과 ROM은 원본보다 작습니다(뒤쪽 빈 영역 정리). 정상입니다.
- xdelta는 압축하지 않은 형식입니다.

## 한글화 내용
- 시나리오 이벤트, 메뉴·명령·도움말·전투 대사, 무장·지명·특기·비책 이름, 무장 사전 열전 256편 등 전체 직접 번역 (외부 기계 번역 미사용)
- 이름 뒤 조사(은/는, 이/가, 을/를, 과/와)를 받침에 맞게 자동 선택
- 무장 사전을 가나다순으로 정렬
- 그림 글자: 메뉴·버튼·제목, 전투 화면의 공격·방어, 특기 이름 31종, 지도 바탕의 지방 이름 등 (원본 위치와 크기에 맞춤)
- 오프닝 영상 자막, 타이틀 로고 위 한글 제목(로고는 그대로)
- 닌텐도 Wi-Fi 커넥션 설정 화면 한국어 표시

## 그대로 둔 것
- **다운로드 플레이로 받는 쪽 기기의 화면은 일본어입니다.** 서명이 걸려 있어 고치지 않았습니다.
- 타이틀 로고와 스테이지 선택 배경의 붓글씨 이름, 오프닝 영상 속 글자(위 화면 자막으로 대신함), 영어 스태프롤, 음성

## 검증 범위
에뮬레이터(DeSmuME)에서 치트로 모든 스테이지를 열고 승리 조건을 바꿔 가며 시나리오 스테이지 51개와 네 시나리오의 결말·스태프롤까지 넘겨 보았습니다. 그 밖에 오프닝, 전란(규칙 설정·평정·동맹·전력 증강·성 증강·전투·승리·패배·전적), 무장 사전, 무장 획득, 환경 설정, Wi-Fi 메뉴와 설정 화면도 확인했습니다. **정상적인 플레이로 처음부터 끝까지 이어서 완주한 것은 아니며, 통신 대전과 실기는 확인하지 못했습니다.** 전투 중 특기 이름은 그림을 원본과 대조했지만 발동 장면을 화면에서 보지는 못했습니다. 문제를 발견하면 Issues에 알려 주세요.

## 스크린샷
| | |
| --- | --- |
| ![오프닝 자막](docs/images/02_opening.png) | ![모드 선택](docs/images/03_mode.png) |
| ![시나리오 선택](docs/images/04_scenario.png) | ![스테이지 선택](docs/images/05_stage.png) |
| ![이벤트](docs/images/06_event.png) | ![군단 편성](docs/images/07_corps.png) |
| ![지도와 명령](docs/images/08_map.png) | ![전투](docs/images/09_battle.png) |
| ![평정](docs/images/10_council.png) | ![전력 증강](docs/images/11_power.png) |
| ![동맹](docs/images/12_alliance.png) | ![전적](docs/images/13_result.png) |
| ![무장 사전](docs/images/14_dictionary.png) | ![무장 획득](docs/images/15_acquire.png) |
| ![전란 규칙 설정](docs/images/16_war.png) | ![다이묘 선택](docs/images/17_daimyo.png) |

## 문서
- [CHANGELOG.md](CHANGELOG.md) — 변경 기록
- [docs/TECHNICAL.md](docs/TECHNICAL.md) — 파일 형식과 한글화 방법
- [docs/BUILD.md](docs/BUILD.md) — 직접 빌드하는 방법
- [docs/FONT_CREDITS.md](docs/FONT_CREDITS.md) — 글꼴
- [RIGHTS.md](RIGHTS.md) — 권리 및 외부 자료
