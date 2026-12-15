# Nood 가이드 — 던전 레벨업 (WoW 포에버 · 호드 1-60) · Polestar용

Polestar 애드온용 커뮤니티 가이드 팩입니다. Polestar가 있어야 동작합니다.
레벨업은 Polestar 기본 가이드로 하고, 던전마다 선행 퀘스트 → 던전 퀘스트 → 던전 → 제출을 Nood 던전 탭으로 따로 안내합니다.
선행 퀘스트를 받을 수 있는 레벨에 탭을 열자는 카드가 뜨고, 던전 레벨이 되면 다시 알려 주고, 다 마치면 탭을 닫자고 알려 줍니다.
Nood 레벨업 가이드(Guidelime용 발컨(BalCon) 던전 레벨업 가이드 참고)도 팩에 그대로 들어 있습니다.

- CurseForge Project ID: 1801649
- Polestar 제작진이 만든 가이드가 아닙니다. 문의·오류 제보는 이 저장소의 Issues 로 해 주세요.

## 구성
- `packs/nood` (영어) · `packs/nood-ko` (한국어): 가이드 원본(`pack.json` + `.guide`). Polestar 공식 컴파일러(`forge`)가 애드온으로 빌드합니다.
- `setup/NoodGuide_Setup`: 처음 접속 때 Polestar 옵션 몇 가지를 맞추는 작은 애드온 (`/nood undo` 로 되돌리기).
- `tools/`: 발컨 Guidelime 가이드에서 `.guide` 원본을 만드는 변환 스크립트 (게임에 넣지 않음).
- `build` 브랜치: GitHub Actions 가 올리는 빌드 결과(검사 로그, 컴파일된 애드온 폴더).

## 배포 방법
`packs/nood/pack.json` 과 `packs/nood-ko/pack.json` 의 `version` 을 새 번호로 바꿔 main 에 올리면
GitHub Actions 가 공식 컴파일러로 검사·빌드하고, 오류가 없으면 태그(v번호)를 만들어 커스포지에 올립니다.
번호에 `-beta` 가 붙으면 Beta, 없으면 Release, `-dev` 가 붙으면 빌드만 하고 배포하지 않습니다.

---

# Nood Guide — Dungeon Leveling (WoW Forever, Horde 1-60) for Polestar

A community guide pack for the Polestar addon. Polestar is required.
Level with Polestar's own guides; Nood's dungeon tabs take each dungeon's prerequisites, quests, run and hand-ins.
A card offers each tab when its prerequisites can be done, tells you again at the dungeon's level, and offers to close it once done.
Nood's own leveling guides (based on the Guidelime guide BalCon Dungeon Leveling) are still in the pack.

- This pack is not made by the Polestar team. Please report problems in this repository's Issues.
