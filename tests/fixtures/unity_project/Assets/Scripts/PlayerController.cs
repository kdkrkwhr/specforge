using UnityEngine;

namespace SpecForgeFixture
{
    [RequireComponent(typeof(Rigidbody))]
    public sealed class PlayerController : MonoBehaviour
    {
        [SerializeField] private float moveSpeed = 6f;
        [SerializeField] private float jumpForce = 7f;

        private Rigidbody _body;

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
            _body.AddForce(Vector3.up * jumpForce, ForceMode.Impulse);
        }
    }
}
