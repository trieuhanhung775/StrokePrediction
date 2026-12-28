
document.addEventListener("DOMContentLoaded", function () {

    // =====================================
    // 1. TỰ ĐỘNG ẨN THÔNG BÁO
    // =====================================

    const alerts = document.querySelectorAll(".alert-message");

    alerts.forEach(function (alert) {

        setTimeout(function () {

            if (!alert.isConnected) return;

            alert.style.transition = "opacity 0.4s ease";
            alert.style.opacity = "0";

            setTimeout(function () {
                alert.remove();
            }, 400);

        }, 5000);

    });


    // =====================================
    // 2. ĐÓNG THÔNG BÁO KHI NHẤN NÚT
    // =====================================

    document.querySelectorAll(".alert-message button").forEach(function (button) {

        button.addEventListener("click", function () {

            const alert = button.closest(".alert-message");

            if (alert) {
                alert.remove();
            }

        });

    });


    // =====================================
    // 3. HIỆN / ẨN MẬT KHẨU
    // =====================================

    document.querySelectorAll(".password-toggle").forEach(function (button) {

        button.addEventListener("click", function () {

            const wrapper = button.closest(".input-wrap");
            const input = wrapper
                ? wrapper.querySelector("input")
                : null;

            if (!input) return;

            const isPassword = input.type === "password";

            input.type = isPassword ? "text" : "password";

            const icon = button.querySelector("i");

            if (icon) {
                icon.classList.toggle("bi-eye", !isPassword);
                icon.classList.toggle("bi-eye-slash", isPassword);
            }

            button.setAttribute(
                "aria-label",
                isPassword ? "Ẩn mật khẩu" : "Hiện mật khẩu"
            );

        });

    });


    // =====================================
    // 4. KIỂM TRA XÁC NHẬN MẬT KHẨU
    // =====================================

    const registerForm = document.querySelector("#registerForm");

    if (registerForm) {

        const password = registerForm.querySelector(
            'input[name="password"]'
        );

        const confirmPassword = registerForm.querySelector(
            'input[name="confirm_password"]'
        );

        if (password && confirmPassword) {

            function validatePassword() {

                if (
                    confirmPassword.value &&
                    password.value !== confirmPassword.value
                ) {
                    confirmPassword.setCustomValidity(
                        "Mật khẩu xác nhận không khớp."
                    );
                } else {
                    confirmPassword.setCustomValidity("");
                }

            }

            password.addEventListener("input", validatePassword);
            confirmPassword.addEventListener("input", validatePassword);

        }

    }


    // =====================================
    // 5. NGĂN GỬI FORM NHIỀU LẦN
    // =====================================

    document.querySelectorAll("form[data-prevent-double-submit]").forEach(
        function (form) {

            form.addEventListener("submit", function () {

                if (!form.checkValidity()) return;

                const submitButton = form.querySelector(
                    'button[type="submit"], input[type="submit"]'
                );

                if (!submitButton) return;

                if (form.dataset.submitting === "true") {
                    return;
                }

                form.dataset.submitting = "true";
                submitButton.disabled = true;

                if (submitButton.tagName === "BUTTON") {
                    submitButton.dataset.originalText =
                        submitButton.innerHTML;

                    submitButton.innerHTML =
                        '<i class="bi bi-arrow-repeat"></i> Đang xử lý...';
                }

            });

        }
    );


    // =====================================
    // 6. XÁC NHẬN THAO TÁC
    // =====================================

    document.querySelectorAll("[data-confirm]").forEach(function (element) {

        element.addEventListener("click", function (event) {

            const message = element.dataset.confirm;

            if (message && !window.confirm(message)) {
                event.preventDefault();
            }

        });

    });

});
