using UnityEngine;

namespace SpecForgeFixture
{
    [RequireComponent(typeof(Rigidbody))]
    public sealed class PlayerController : MonoBehaviour
    {
        [SerializeField] private float moveSpeed = 6f;
        [SerializeField] private float jumpForce = 7f;

        private Rigidbody _body;
        private const int JumpLimit = 2;
        private int _jumpsLeft = JumpLimit;

        private void Awake()
        {
            _body = GetComponent<Rigidbody>();
        }

        private void Update()
        {
            var input = new Vector3(Input.GetAxis("Horizontal"), 0f, Input.GetAxis("Vertical"));
            _body.MovePosition(transform.position + input * (moveSpeed * Time.deltaTime));
        }

        public void Jump()
        {
            if (_jumpsLeft == 0) return;
            --_jumpsLeft;
            _body.AddForce(Vector3.up * jumpForce, ForceMode.Impulse);
        }

        private void OnCollisionEnter(Collision collision)
        {
            for (int i = 0; i < collision.contactCount; ++i)
            {
                if (Vector3.Dot(collision.GetContact(i).normal, Vector3.up) < 0.6f) continue;
                _jumpsLeft = JumpLimit;
                return;
            }
        }
    }
}
