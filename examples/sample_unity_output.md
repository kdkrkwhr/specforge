# Allow one midair jump in SkyRunner

> **Specforge · ZERO_DOC** · target: `tests/fixtures/unity_project`

## 1. Objective

“Let the player jump once more in the air.” Apply the existing impulse to the first two calls.
Ignore further calls until the player lands. Brushing a vertical wall must leave the limit intact.

## 2. Evidence ledger

| Observation | Source |
|---|---|
| Movement and jumps use the same Rigidbody. | `Assets/Scripts/PlayerController.cs:11-21` |
| Every call currently adds upward impulse. There is no counter. | `Assets/Scripts/PlayerController.cs:24-27` |
| The default impulse is 7. | `Assets/Scripts/PlayerController.cs:9` |
| The fixture records Unity 2022.3.16f1. | `ProjectSettings/ProjectVersion.txt:1` |

## 3. Assumptions

- Start with two jumps, including when spawning in the air or walking off a platform. Confirm with the designer if falling should consume a jump.
- Treat a contact as ground when the dot product of its normal and world up is at least 0.6. A vertical wall gives 0 and a level floor gives 1. Review this threshold against the intended slopes.
- The caller invokes `Jump()` once per press. The check calls it directly.

## 4. Scope

Limit jumps, restore them on landing and add a physics check. Keep input bindings, movement speed,
impulse, camera and animation unchanged.

## 5. Target files

| Path | Action | Purpose |
|---|---|---|
| `Assets/Scripts/PlayerController.cs` | MODIFY | Count jumps and restore them on floor contact. |
| `Assets/Scripts/DoubleJumpChecks.cs` | CREATE [NEW] | Exercise the component in Play Mode without interactive input. |

## 6. Implementation

1. Create a player of mass 1, a floor and a wall in an isolated physics scene. Demonstrate that the original controller gains upward speed on the third call.
2. Give the controller two jumps. Return immediately at zero. Otherwise decrement the counter and apply the existing impulse.
3. On collision entry, check each contact normal. Restore two jumps on the first ground contact. Preserve the counter on wall contact.
4. Run the same physics check. Exit without saving the scene.

## 7. Guardrails

- Never hand-edit dependency lockfiles. Regenerate them with the project's package manager instead.
- Treat binary and generated assets as read-only unless the task explicitly targets them.
- Prefer additive changes; do not delete or rewrite files outside the task's stated scope.
- Unity project: never edit .unity, .prefab, .mat, .asset, or .meta YAML files directly. Serialized YAML carries fileIDs/guids that corrupt the project when hand-patched.
- Implement behaviour through runtime C# scripts injected or attached at runtime (e.g. a bootstrap component under Assets/Scripts) instead of editing scene or prefab YAML.
- Scenes, prefabs, and materials should only be changed through the Unity Editor or a dedicated Editor script.
- Respect .meta files: they must stay paired 1:1 with their assets; never delete or regenerate them by hand.

## 8. Verification

Keep the scan fixture intact. Copy the two target scripts into an empty 3D project in the matching editor.
Run from that project root with Unity pointing to the editor executable. The check exits from Play Mode.

```sh
Unity -batchmode -nographics -projectPath . -executeMethod SpecForgeFixture.DoubleJumpChecks.Run -logFile -
```

## 9. Done criteria

- [ ] Each of the first two jumps increases vertical speed by at least 6 units per second after one physics step.
- [ ] Neither the third attempt nor another attempt after touching the wall increases vertical speed.
- [ ] After landing, two jumps succeed and a third is blocked.
- [ ] The log contains `JumpChecks PASS 7/7` once and Unity exits with code 0.
- [ ] The original files outside the target table are unchanged.

## 10. Rollback and handoff

Discard the temporary project. When integrating this into a game, test the input wiring and the feel of jumps on slopes separately.
