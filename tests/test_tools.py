from jsonschema import Draft202012Validator
from pydantic.json_schema import GenerateJsonSchema
from pydantic_ai._function_schema import function_schema

from cv.agents.tools import find_answers, read_all_questions


def test_tools_generate_schemas() -> None:
    """Fails if pydantic cannot render tools' signature as JSON Schema."""
    a = function_schema(find_answers, GenerateJsonSchema).json_schema
    b = function_schema(read_all_questions, GenerateJsonSchema).json_schema
    Draft202012Validator.check_schema(a)
    Draft202012Validator.check_schema(b)
