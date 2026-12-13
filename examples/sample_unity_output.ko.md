# SkyRunner에서 착지 전 세 번째 점프 막기

> **Specforge · ZERO_DOC** · target: `tests/fixtures/unity_project`

## 1. 목표

“플레이어가 공중에서 한 번 더 점프할 수 있게 해 줘.” 첫 번째와 두 번째 호출에는 각각 기존 충격량을 적용한다.
그 뒤의 입력은 바닥에 착지할 때까지 무시한다. 벽을 스쳐도 점프 횟수는 돌아오지 않는다.

## 2. 근거

| 관찰 | 근거 |
|---|---|
| 이동과 점프가 같은 Rigidbody를 사용한다. | `Assets/Scripts/PlayerController.cs:11-21` |
| 점프는 호출할 때마다 위쪽으로 충격량을 더한다. 현재 횟수 제한은 없다. | `Assets/Scripts/PlayerController.cs:24-27` |
| 점프 충격량의 기본값은 7이다. | `Assets/Scripts/PlayerController.cs:9` |
| 에디터 버전은 2022.3.16f1이다. | `ProjectSettings/ProjectVersion.txt:1` |

## 3. 가정

- 생성 직후에는 점프 두 번을 허용한다. 공중에서 생성할 때나 발판에서 걸어 내려갈 때도 같은 규칙이다. 별도 규칙이 필요하면 구현 전에 확인한다.
- 접촉 법선과 위쪽 단위 벡터의 내적이 0.6 이상이면 바닥이다. 수직 벽은 0, 수평 바닥은 1이다. 경사 제한을 바꾸려면 이 기준과 테스트를 함께 검토한다.
- 기존 입력 코드가 매 입력마다 `Jump()`를 한 번 호출한다고 가정한다. 이 예제는 해당 메서드를 직접 호출한다.

## 4. 범위

점프 횟수와 착지 판정, 자동 물리 검사를 추가한다. 키 바인딩, 이동 속도, 충격량, 카메라와 애니메이션은 유지한다.

## 5. 대상 파일

| 경로 | 작업 | 목적 |
|---|---|---|
| `Assets/Scripts/PlayerController.cs` | MODIFY | 남은 횟수를 관리하고 바닥 접촉 시 복구한다. |
| `Assets/Scripts/DoubleJumpChecks.cs` | CREATE [NEW] | 에디터 전용 검사에서 외부 입력 없이 움직임을 측정한다. |

## 6. 구현 순서

1. 질량 1인 플레이어와 바닥, 수직 벽을 임시 물리 장면에 만든다. 기존 코드로 세 번째 호출 시 수직 속도가 증가하는 실패를 재현한다.
2. 남은 횟수를 2로 초기화한다. 0이면 즉시 반환하고 그 외에는 1을 뺀 뒤 기존 충격량을 적용한다.
3. 충돌이 시작될 때 각 접촉 법선을 검사한다. 바닥이 하나라도 있으면 횟수를 2로 복구한다. 수직 벽만 닿은 경우에는 유지한다.
4. 동일한 물리 검사를 반복한다. 종료 전에 장면을 저장하지 않는다.

## 7. 보호 규칙

- Never hand-edit dependency lockfiles. Regenerate them with the project's package manager instead.
- Treat binary and generated assets as read-only unless the task explicitly targets them.
- Prefer additive changes; do not delete or rewrite files outside the task's stated scope.
- Unity project: never edit .unity, .prefab, .mat, .asset, or .meta YAML files directly. Serialized YAML carries fileIDs/guids that corrupt the project when hand-patched.
- Implement behaviour through runtime C# scripts injected or attached at runtime (e.g. a bootstrap component under Assets/Scripts) instead of editing scene or prefab YAML.
- Scenes, prefabs, and materials should only be changed through the Unity Editor or a dedicated Editor script.
- Respect .meta files: they must stay paired 1:1 with their assets; never delete or regenerate them by hand.

## 8. 검증

원본은 스캔용이다. 동일 버전의 빈 3D 프로젝트에 대상 C# 파일 두 개만 넣고 프로젝트 루트에서 실행한다.
Unity는 에디터 실행 파일을 가리켜야 한다. 검사 코드가 플레이 모드에서 직접 종료하므로 자동 종료 옵션은 넣지 않는다.

```sh
Unity -batchmode -nographics -projectPath . -executeMethod SpecForgeFixture.DoubleJumpChecks.Run -logFile -
```

## 9. 완료 기준

- [ ] 첫 점프와 공중 점프는 각각 한 물리 단계 뒤에 수직 속도를 초당 6 이상 증가시킨다.
- [ ] 세 번째 호출과 벽에 닿은 뒤의 추가 호출은 수직 속도를 증가시키지 않는다.
- [ ] 착지한 뒤 첫 점프와 공중 점프가 다시 허용되며 세 번째 호출은 차단된다.
- [ ] 로그에 `JumpChecks PASS 7/7`이 한 번 기록되고 에디터가 종료 코드 0을 반환한다.
- [ ] 대상 파일 이외의 원본 파일은 그대로다.

## 10. 되돌리기와 인계

검사에 쓴 빈 프로젝트는 폐기할 수 있다. 결과를 이식할 때는 입력 연결과 실제 경사면에서의 플레이 감각을 별도로 확인한다.
