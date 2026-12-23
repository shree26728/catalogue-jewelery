import unittest
from unittest.mock import Mock, patch

from fastapi import HTTPException

from app.modules.users import routers


class RegistrationPhoneTests(unittest.TestCase):
    @patch.object(routers.auth, "get_user")
    def test_registration_requires_matching_firebase_phone_before_database_access(self, get_user):
        details = dict(full_name="Test User", email="test@example.org", mobile_number="+919876543210")
        get_user.return_value.email_verified = True
        get_user.return_value.email = details["email"]
        for register, request in (
            (routers.register_shop, routers.ShopRegistrationRequest(**details, shop_name="Test Shop")),
            (routers.register_employee, routers.EmployeeRegistrationRequest(**details, shop_code="ABCDE")),
        ):
            for number in (None, "+919876543211", details["mobile_number"]):
                with self.subTest(route=register.__name__, number=number):
                    get_user.return_value.phone_number = number
                    db = Mock()
                    db.scalar.side_effect = RuntimeError("Reached database")
                    if number == details["mobile_number"]:
                        with self.assertRaisesRegex(RuntimeError, "Reached database"):
                            register(request, {"uid": "test"}, db)
                    else:
                        with self.assertRaises(HTTPException) as error:
                            register(request, {"uid": "test"}, db)
                        self.assertEqual(error.exception.status_code, 403)
                        db.scalar.assert_not_called()
