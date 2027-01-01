import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class V2AuthUiAssetsTests(unittest.TestCase):
    def test_login_and_registration_have_password_visibility_controls(self):
        template = (ROOT / "templates/v2/today.html").read_text(encoding="utf-8")
        script = (ROOT / "static/v2/today.js").read_text(encoding="utf-8")
        core_ui = (ROOT / "static/v2/core_ui.js").read_text(encoding="utf-8")
        styles = (ROOT / "static/v2/css/today.css").read_text(encoding="utf-8")

        self.assertIn('data-password-toggle="login-password"', template)
        self.assertIn('data-password-toggle="register-password"', template)
        self.assertIn('minlength="12"', template)
        self.assertIn("Не менее 12 символов", template)
        self.assertIn('autocapitalize="none"', template)
        self.assertIn('core_ui.js?v={{ asset_version }}', template)
        self.assertIn("button.dataset.passwordToggle", core_ui)
        self.assertIn('input.type = reveal ? "text" : "password"', core_ui)
        self.assertIn("loginPassword?.select()", script)
        self.assertIn(".fc-password-toggle::before", styles)

    def test_login_error_keeps_credentials_for_correction(self):
        script = (ROOT / "static/v2/today.js").read_text(encoding="utf-8")
        login_handler = script[script.index('loginForm?.addEventListener("submit"'):]
        login_handler = login_handler[:login_handler.index('document.getElementById("finance-add-income-date")')]
        self.assertIn("loginMessage.textContent = rateLimited", login_handler)
        self.assertIn("Проверьте раскладку, регистр букв и пароль", login_handler)
        self.assertIn("Подождите примерно", login_handler)
        self.assertIn('response.headers.get("Retry-After")', login_handler)
        self.assertIn("loginPassword?.focus()", login_handler)
        self.assertIn("loginPassword?.select()", login_handler)
        self.assertNotIn("loginForm.reset()", login_handler.split("} catch (error) {", 1)[1])


if __name__ == "__main__":
    unittest.main()
