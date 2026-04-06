"""Tests for the script node handler."""

import pytest
from app.core.dag_engine.nodes.script import handle_script


class TestScriptNode:
    @pytest.mark.asyncio
    async def test_basic_script(self):
        result = await handle_script(
            config={"code": "result['total'] = sum(inputs['numbers'])"},
            inputs={"numbers": [1, 2, 3]},
            context={},
        )
        assert result["total"] == 6

    @pytest.mark.asyncio
    async def test_empty_code(self):
        result = await handle_script(config={"code": ""}, inputs={}, context={})
        assert "error" in result

    @pytest.mark.asyncio
    async def test_no_code(self):
        result = await handle_script(config={}, inputs={}, context={})
        assert "error" in result

    @pytest.mark.asyncio
    async def test_script_with_json(self):
        result = await handle_script(
            config={"code": "result['data'] = json.dumps({'key': 'value'})"},
            inputs={},
            context={},
        )
        assert "key" in result["data"]

    @pytest.mark.asyncio
    async def test_result_not_dict_wrapped(self):
        result = await handle_script(
            config={"code": "result = 'hello'"},
            inputs={},
            context={},
        )
        assert result == {"value": "hello"}

    @pytest.mark.asyncio
    async def test_runtime_error_returns_error(self):
        result = await handle_script(
            config={"code": "result['x'] = 1 / 0"},
            inputs={},
            context={},
        )
        assert "error" in result

    @pytest.mark.asyncio
    async def test_import_blocked(self):
        result = await handle_script(
            config={"code": "import os\nresult['cwd'] = os.getcwd()"},
            inputs={},
            context={},
        )
        assert "error" in result

    @pytest.mark.asyncio
    async def test_type_not_in_builtins(self):
        result = await handle_script(
            config={"code": "result['t'] = type(1)"},
            inputs={},
            context={},
        )
        assert "error" in result

    @pytest.mark.asyncio
    async def test_unsupported_sandbox_type(self):
        result = await handle_script(
            config={"code": "x=1", "sandbox_type": "docker"},
            inputs={},
            context={},
        )
        assert "error" in result
        assert "not implemented" in result["error"].lower()
