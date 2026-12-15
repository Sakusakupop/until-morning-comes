using UnityEngine;
using UnityEngine.InputSystem;

[RequireComponent(typeof(Rigidbody2D))]
[RequireComponent(typeof(CircleCollider2D))]
public class PlayerController : MonoBehaviour
{
    [SerializeField] private float moveSpeed = 2.4f;
    [SerializeField] private float collisionRadius = 0.18f;

    private Rigidbody2D rb;
    private CircleCollider2D circleCollider;
    private Vector2 moveInput;

    private void Awake()
    {
        rb = GetComponent<Rigidbody2D>();
        circleCollider = GetComponent<CircleCollider2D>();

        // トップダウン移動では重力を使わない
        rb.gravityScale = 0f;
        rb.freezeRotation = true;

        // Inspectorで設定した値を当たり判定に反映
        circleCollider.radius += collisionRadius;
    }

    private void Update()
    {
        if (Keyboard.current == null)
        {
            moveInput = Vector2.zero;
            return;
        }

        float x = (Keyboard.current.dKey.isPressed ? 1f : 0f)
                - (Keyboard.current.aKey.isPressed ? 1f : 0f);

        float y = (Keyboard.current.wKey.isPressed ? 1f : 0f)
                - (Keyboard.current.sKey.isPressed ? 1f : 0f);

        moveInput = new Vector2(x, y);

        // 斜め移動が速くならないようにする
        if (moveInput.sqrMagnitude > 1f)
        {
            moveInput.Normalize();
        }
    }

    private void FixedUpdate()
    {
        // キーを押していないときは停止
        rb.linearVelocity = moveInput == Vector2.zero
            ? Vector2.zero
            : moveInput * moveSpeed;
    }

    private void OnDisable()
    {
        if (rb != null)
        {
            rb.linearVelocity = Vector2.zero;
        }
    }
}