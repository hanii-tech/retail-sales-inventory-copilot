import os
import unittest
from unittest.mock import patch, MagicMock

from gemini_service import (
	_format_evidence,
    generate_response,
    GeminiServiceError,
)


class TestGeminiService(unittest.TestCase):

    def test_dataclass_evidence_is_labeled(self):
        class Evidence:
            __dataclass_fields__ = {"product_name": None, "current_stock": None}
            product_name = "Remote Control Car"
            current_stock = 7

        formatted = _format_evidence([Evidence()])

        self.assertIn("Product Name: Remote Control Car", formatted)
        self.assertIn("Current Stock: 7", formatted)

    def test_empty_question_is_rejected(self):
        with self.assertRaises(ValueError):
            generate_response("", "some evidence")

    @patch("gemini_service.genai.Client")
    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"})
    def test_generate_response_returns_gemini_text(
        self,
        mock_client_class
    ):
        mock_client = MagicMock()
        mock_response = MagicMock()

        mock_response.text = "Remote Control Car needs replenishment."
        mock_client.models.generate_content.return_value = mock_response
        mock_client_class.return_value = mock_client

        result = generate_response(
            "Which products need reordering?",
            "Remote Control Car | Stock: 7 | Reorder Level: 8"
        )

        self.assertEqual(
            result,
            "Remote Control Car needs replenishment."
        )

        mock_client.models.generate_content.assert_called_once()

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_api_key_is_handled(self):
        with self.assertRaises(GeminiServiceError):
            generate_response(
                "Which products need reordering?",
                "Remote Control Car | Stock: 7"
            )

    @patch("gemini_service.genai.Client")
    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"})
    def test_analytics_evidence_is_sent_to_gemini(
        self,
        mock_client_class
    ):
        mock_client = MagicMock()
        mock_response = MagicMock()

        mock_response.text = "The product needs replenishment."
        mock_client.models.generate_content.return_value = mock_response
        mock_client_class.return_value = mock_client

        question = "Which products need reordering?"
        evidence = "Remote Control Car | Stock: 7 | Reorder Level: 8"

        generate_response(question, evidence)

        call_args = mock_client.models.generate_content.call_args

        prompt = call_args.kwargs["contents"]

        self.assertIn(question, prompt)
        self.assertIn(evidence, prompt)

    @patch("gemini_service.genai.Client")
    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"})
    def test_gemini_failure_is_handled(
        self,
        mock_client_class
    ):
        mock_client = MagicMock()

        mock_client.models.generate_content.side_effect = Exception(
            "API unavailable"
        )

        mock_client_class.return_value = mock_client

        with self.assertRaises(GeminiServiceError):
            generate_response(
                "Which products need reordering?",
                "Remote Control Car | Stock: 7"
            )


if __name__ == "__main__":
    unittest.main()