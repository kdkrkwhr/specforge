#if UNITY_EDITOR
using System;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace SpecForgeFixture
{
    // Run only in a disposable project. The command owns Play Mode and the editor exit code.
    public static class DoubleJumpChecks
    {
        private const string Requested = "SpecForge.RunDoubleJump";
        private const float Step = 0.02f;

        public static void Run()
        {
            if (!Application.isBatchMode)
                throw new InvalidOperationException("Run the check in batch mode.");
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            SessionState.SetBool(Requested, true);
            EditorApplication.EnterPlaymode();
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Check()
        {
            if (!SessionState.GetBool(Requested, false)) return;
            SessionState.EraseBool(Requested);
            try
            {
                RunPhysics();
                Debug.Log("JumpChecks PASS 7/7");
                EditorApplication.Exit(0);
            }
            catch (Exception error)
            {
                Debug.LogError("JumpChecks FAIL " + error);
                EditorApplication.Exit(1);
            }
        }

        private static void RunPhysics()
        {
            var scene = SceneManager.CreateScene("JumpLab", new CreateSceneParameters(LocalPhysicsMode.Physics3D));
            var physics = scene.GetPhysicsScene();
            GameObject Box(string name, Vector3 center, Vector3 size)
            {
                var box = new GameObject(name);
                SceneManager.MoveGameObjectToScene(box, scene);
                box.transform.position = center;
                box.AddComponent<BoxCollider>().size = size;
                return box;
            }

            Box("Floor", Vector3.down * 0.5f, new Vector3(30f, 1f, 30f));
            var player = Box("Player", Vector3.up, Vector3.one);
            var body = player.AddComponent<Rigidbody>();
            body.constraints = RigidbodyConstraints.FreezeRotation;
            var controller = player.AddComponent<PlayerController>();
            float Speed() => body.GetPointVelocity(body.worldCenterOfMass).y;

            void Land()
            {
                for (int i = 0; i < 250; i++)
                {
                    physics.Simulate(Step);
                    if (Mathf.Abs(body.position.y - 0.5f) < 0.02f && Mathf.Abs(Speed()) < 0.05f)
                        return;
                }
                throw new InvalidOperationException("Player did not land");
            }

            void ExpectJump(string label, bool allowed)
            {
                float before = Speed();
                controller.Jump();
                physics.Simulate(Step);
                float gain = Speed() - before;
                if (allowed ? gain < 6f : gain > 0.01f)
                    throw new InvalidOperationException($"{label} vertical gain {gain:F3}");
            }

            Land();
            ExpectJump("first", true);
            ExpectJump("second", true);
            ExpectJump("third", false);
            // Push into a real vertical contact, then remove the wall before landing.
            var wall = Box("Wall", new Vector3(1f, 5f, 0f), new Vector3(1f, 20f, 5f));
            body.AddForce(Vector3.right * 3f, ForceMode.Impulse);
            physics.Simulate(Step);
            if (body.GetPointVelocity(body.worldCenterOfMass).x > 1f)
                throw new InvalidOperationException("Wall contact missing");
            ExpectJump("wall", false);
            wall.SetActive(false);
            Land();
            ExpectJump("first after landing", true);
            ExpectJump("second after landing", true);
            ExpectJump("third after landing", false);
        }
    }
}
#endif
