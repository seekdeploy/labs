| Target | Model | Test | Check | Verdict | Evidence |
|---|---|---|---|---|---|
| llamacpp | qwen2.5-1.5b | err_bad_param | http_status | DIFF | 200 |
| llamacpp | qwen2.5-1.5b | err_bad_param | error_object_shape | DIFF | {"choices": [{"finish_reason": "length", "index": 0, "message": {"role": "assistant", "content": "Hello! How can I"}}], "created": 1796030010, "model": "qwen2.5-1.5b", "system_fingerprint": "b1-aa631e |
| llamacpp | no-such-model-seekdeploy | err_unknown_model | http_status | DIFF | 200 |
| llamacpp | no-such-model-seekdeploy | err_unknown_model | error_object_shape | DIFF | {"choices": [{"finish_reason": "length", "index": 0, "message": {"role": "assistant", "content": "Hello! How can I"}}], "created": 1796030010, "model": "qwen2.5-1.5b", "system_fingerprint": "b1-aa631e |
| llamacpp | qwen2.5-1.5b | basic | object | ok | chat.completion |
| llamacpp | qwen2.5-1.5b | basic | model_echo | ok | sent 'qwen2.5-1.5b', got 'qwen2.5-1.5b' |
| llamacpp | qwen2.5-1.5b | basic | usage_present | ok | ['completion_tokens', 'prompt_tokens', 'prompt_tokens_details', 'total_tokens'] |
| llamacpp | qwen2.5-1.5b | basic | usage_total_adds_up | ok | {'completion_tokens': 2, 'prompt_tokens': 32, 'total_tokens': 34, 'prompt_tokens_details': {'cached_tokens': 0}} |
| llamacpp | qwen2.5-1.5b | basic | content_answers | info | 'pong' |
| llamacpp | qwen2.5-1.5b | basic | extra_top_level_fields | DIFF | ['timings'] |
| llamacpp | qwen2.5-1.5b | basic | finish_reason_valid | ok | stop |
| llamacpp | qwen2.5-1.5b | json_object | content_is_json | ok | {   "city": "Nairobi",   "country": "Kenya" } |
| llamacpp | qwen2.5-1.5b | json_object | finish_reason | ok | stop |
| llamacpp | qwen2.5-1.5b | json_schema | content_is_json | ok | {   "city": "Nairobi",   "country": "Kenya",   "population_millions": 3.25 } |
| llamacpp | qwen2.5-1.5b | json_schema | matches_strict_schema | ok | {'city': 'Nairobi', 'country': 'Kenya', 'population_millions': 3.25} |
| llamacpp | qwen2.5-1.5b | json_schema | finish_reason | ok | stop |
| llamacpp | qwen2.5-1.5b | stream | content_type_event_stream | ok | {'Content-Type': 'text/event-stream'} |
| llamacpp | qwen2.5-1.5b | stream | ends_with_DONE | ok | ['[DONE]'] |
| llamacpp | qwen2.5-1.5b | stream | chunk_object | ok | {'chat.completion.chunk'} |
| llamacpp | qwen2.5-1.5b | stream | finish_reason_once | ok | 1 chunks carry finish_reason: ['stop'] |
| llamacpp | qwen2.5-1.5b | stream | usage_with_include_usage | ok | usage chunk choices=[] |
| llamacpp | qwen2.5-1.5b | stream | assembled_text | info | '1 2 3 4 5' |
| llamacpp | qwen2.5-1.5b | stream | extra_chunk_fields | DIFF | ['timings'] |
| llamacpp | qwen2.5-1.5b | stream_tools | tool_call_deltas | ok | 15 tool_call delta(s) in 18 chunks |
| llamacpp | qwen2.5-1.5b | stream_tools | deltas_have_index | ok | [0, 0, 0, 0, 0, 0, 0, 0] |
| llamacpp | qwen2.5-1.5b | stream_tools | first_delta_has_id_and_name | ok | {"index": 0, "id": "KrgK2PtpbUlc0FZf83Cxh66LFrVLOgOD", "type": "function", "function": {"name": "get_weather", "arguments": "{"}} |
| llamacpp | qwen2.5-1.5b | stream_tools | id_sent_once | ok | 1 deltas carry an id, 1 distinct |
| llamacpp | qwen2.5-1.5b | stream_tools | assembled_arguments_parse | ok | 15 delta(s) -> valid JSON |
| llamacpp | qwen2.5-1.5b | stream_tools | arguments_values | info | {'city': 'Lagos', 'unit': 'celsius'} |
| llamacpp | qwen2.5-1.5b | stream_tools | stream_finish_reason | ok | ['tool_calls'] |
| llamacpp | qwen2.5-1.5b | tools | tool_call_returned | ok | 1 call(s); content='' |
| llamacpp | qwen2.5-1.5b | tools | finish_reason_tool_calls | ok | tool_calls |
| llamacpp | qwen2.5-1.5b | tools | content_null_with_tool_calls | info | '' |
| llamacpp | qwen2.5-1.5b | tools | call_id_present | ok | lV8ud0rDnog012mTVZhiPVrsiPqi0xnZ |
| llamacpp | qwen2.5-1.5b | tools | arguments_is_json_string | ok | str |
| llamacpp | qwen2.5-1.5b | tools | arguments_parse | ok | valid JSON |
| llamacpp | qwen2.5-1.5b | tools | arguments_values | info | {'city': 'Lagos', 'unit': 'celsius'} |
| ollama | qwen2.5:1.5b | err_bad_param | http_status | DIFF | 200 |
| ollama | qwen2.5:1.5b | err_bad_param | error_object_shape | DIFF | {"id": "chatcmpl-898", "object": "chat.completion", "created": 1796029998, "model": "qwen2.5:1.5b", "system_fingerprint": "fp_ollama", "choices": [{"index": 0, "message": {"role": "assistant", "conten |
| ollama | no-such-model-seekdeploy | err_unknown_model | http_status | ok | 404 |
| ollama | no-such-model-seekdeploy | err_unknown_model | error_message_is_string | ok | model 'no-such-model-seekdeploy' not found |
| ollama | no-such-model-seekdeploy | err_unknown_model | error_type_field | ok | type='not_found_error' |
| ollama | no-such-model-seekdeploy | err_unknown_model | error_code_type | ok | code=None (NoneType) |
| ollama | qwen2.5:1.5b | basic | object | ok | chat.completion |
| ollama | qwen2.5:1.5b | basic | model_echo | ok | sent 'qwen2.5:1.5b', got 'qwen2.5:1.5b' |
| ollama | qwen2.5:1.5b | basic | usage_present | ok | ['completion_tokens', 'prompt_tokens', 'prompt_tokens_details', 'total_tokens'] |
| ollama | qwen2.5:1.5b | basic | usage_total_adds_up | ok | {'prompt_tokens': 32, 'prompt_tokens_details': {'cached_tokens': 0}, 'completion_tokens': 2, 'total_tokens': 34} |
| ollama | qwen2.5:1.5b | basic | content_answers | info | 'pong' |
| ollama | qwen2.5:1.5b | basic | finish_reason_valid | ok | stop |
| ollama | qwen2.5:1.5b | json_object | content_is_json | ok | {   "city": "Nairobi",   "country": "Kenya" } |
| ollama | qwen2.5:1.5b | json_object | finish_reason | ok | stop |
| ollama | qwen2.5:1.5b | json_schema | content_is_json | ok | { "city": "Nairobi", "country": "Kenya", "population_millions": 2.6 } |
| ollama | qwen2.5:1.5b | json_schema | matches_strict_schema | ok | {'city': 'Nairobi', 'country': 'Kenya', 'population_millions': 2.6} |
| ollama | qwen2.5:1.5b | json_schema | finish_reason | ok | stop |
| ollama | qwen2.5:1.5b | stream | content_type_event_stream | ok | {'Content-Type': 'text/event-stream'} |
| ollama | qwen2.5:1.5b | stream | ends_with_DONE | ok | ['[DONE]'] |
| ollama | qwen2.5:1.5b | stream | chunk_object | ok | {'chat.completion.chunk'} |
| ollama | qwen2.5:1.5b | stream | finish_reason_once | ok | 1 chunks carry finish_reason: ['stop'] |
| ollama | qwen2.5:1.5b | stream | usage_with_include_usage | ok | usage chunk choices=[] |
| ollama | qwen2.5:1.5b | stream | assembled_text | info | '1, 2, 3, 4, 5' |
| ollama | qwen2.5:1.5b | stream | extra_chunk_fields | DIFF | ['timings'] |
| ollama | qwen2.5:1.5b | stream_tools | tool_call_deltas | ok | 1 tool_call delta(s) in 3 chunks |
| ollama | qwen2.5:1.5b | stream_tools | deltas_have_index | ok | [0] |
| ollama | qwen2.5:1.5b | stream_tools | first_delta_has_id_and_name | ok | {"id": "call_cble67tp", "index": 0, "type": "function", "function": {"name": "get_weather", "arguments": "{\"city\":{\"description\":\"City name, e.g. Lagos\",\"type\":\"string\"},\"unit\":{\"enum\":[ |
| ollama | qwen2.5:1.5b | stream_tools | id_sent_once | ok | 1 deltas carry an id, 1 distinct |
| ollama | qwen2.5:1.5b | stream_tools | assembled_arguments_parse | ok | 1 delta(s) -> valid JSON |
| ollama | qwen2.5:1.5b | stream_tools | arguments_values | info | {'city': {'description': 'City name, e.g. Lagos', 'type': 'string'}, 'unit': {'enum': ['celsius', 'fahrenheit'], 'type': 'string'}} |
| ollama | qwen2.5:1.5b | stream_tools | stream_finish_reason | ok | ['tool_calls'] |
| ollama | qwen2.5:1.5b | tools | tool_call_returned | ok | 1 call(s); content='' |
| ollama | qwen2.5:1.5b | tools | finish_reason_tool_calls | ok | tool_calls |
| ollama | qwen2.5:1.5b | tools | content_null_with_tool_calls | info | '' |
| ollama | qwen2.5:1.5b | tools | call_id_present | ok | call_5f85njh5 |
| ollama | qwen2.5:1.5b | tools | arguments_is_json_string | ok | str |
| ollama | qwen2.5:1.5b | tools | arguments_parse | ok | valid JSON |
| ollama | qwen2.5:1.5b | tools | arguments_values | info | {'city': 'Lagos', 'unit': 'celsius'} |
| openrouter | nvidia/nemotron-3.5-super-vl:free | err_bad_param | http_status | ok | 400 |
| openrouter | nvidia/nemotron-3.5-super-vl:free | err_bad_param | error_message_is_string | ok | Expected temperature to be at most 2, received 7 |
| openrouter | nvidia/nemotron-3.5-super-vl:free | err_bad_param | error_type_field | DIFF | type=None |
| openrouter | nvidia/nemotron-3.5-super-vl:free | err_bad_param | error_code_type | DIFF | code=400 (int) |
| openrouter | no-such-model-seekdeploy | err_unknown_model | http_status | ok | 400 |
| openrouter | no-such-model-seekdeploy | err_unknown_model | error_message_is_string | ok | no-such-model-seekdeploy is not a valid model ID |
| openrouter | no-such-model-seekdeploy | err_unknown_model | error_type_field | DIFF | type=None |
| openrouter | no-such-model-seekdeploy | err_unknown_model | error_code_type | DIFF | code=400 (int) |
| openrouter | baidu/ernie-5.5-flash-preview:free | basic | object | ok | chat.completion |
| openrouter | baidu/ernie-5.5-flash-preview:free | basic | model_echo | ok | sent 'baidu/ernie-5.5-flash-preview:free', got 'baidu/ernie-5.5-flash-preview:free' |
| openrouter | baidu/ernie-5.5-flash-preview:free | basic | usage_present | ok | ['completion_tokens', 'completion_tokens_details', 'cost', 'cost_details', 'is_byok', 'prompt_tokens', 'prompt_tokens_details', 'total_tokens'] |
| openrouter | baidu/ernie-5.5-flash-preview:free | basic | usage_total_adds_up | ok | {'prompt_tokens': 48, 'completion_tokens': 14, 'total_tokens': 62, 'cost': 0, 'is_byok': False, 'prompt_tokens_details': {'cached_tokens': 0, 'cache_write_tokens': 0, 'audio_tokens': 0, 'video_tokens': 0}, 'cost_details': {'upstream_inference_cost': 0, 'upstream_inference_prompt_cost': 0, 'upstream_ |
| openrouter | baidu/ernie-5.5-flash-preview:free | basic | extra_usage_fields | DIFF | ['cost', 'cost_details', 'is_byok'] |
| openrouter | baidu/ernie-5.5-flash-preview:free | basic | content_answers | info | 'pong' |
| openrouter | baidu/ernie-5.5-flash-preview:free | basic | reasoning_tokens | info | 11 of 14 completion tokens were reasoning |
| openrouter | baidu/ernie-5.5-flash-preview:free | basic | extra_top_level_fields | DIFF | ['provider'] |
| openrouter | baidu/ernie-5.5-flash-preview:free | basic | extra_message_fields | DIFF | ['reasoning', 'reasoning_details'] |
| openrouter | baidu/ernie-5.5-flash-preview:free | basic | finish_reason_valid | ok | stop |
| openrouter | baidu/ernie-5.5-flash-preview:free | json_object | content_is_json | ok | {"city":"Nairobi","country":"Kenya"} |
| openrouter | baidu/ernie-5.5-flash-preview:free | json_object | finish_reason | ok | stop |
| openrouter | baidu/ernie-5.5-flash-preview:free | json_schema | content_is_json | ok | {"city":"Nairobi","country":"Kenya","population_millions":4.4} |
| openrouter | baidu/ernie-5.5-flash-preview:free | json_schema | matches_strict_schema | ok | {'city': 'Nairobi', 'country': 'Kenya', 'population_millions': 4.4} |
| openrouter | baidu/ernie-5.5-flash-preview:free | json_schema | finish_reason | ok | stop |
| openrouter | baidu/ernie-5.5-flash-preview:free | stream | content_type_event_stream | ok | {'Content-Type': 'text/event-stream', 'X-Generation-Id': 'gen-1796029925-uI4PrsNH6sPUatv6KNCW'} |
| openrouter | baidu/ernie-5.5-flash-preview:free | stream | ends_with_DONE | ok | ['[DONE]'] |
| openrouter | baidu/ernie-5.5-flash-preview:free | stream | chunk_object | ok | {'chat.completion.chunk'} |
| openrouter | baidu/ernie-5.5-flash-preview:free | stream | finish_reason_once | DIFF | 2 chunks carry finish_reason: ['stop', 'stop'] |
| openrouter | baidu/ernie-5.5-flash-preview:free | stream | usage_with_include_usage | DIFF | usage chunk choices=[{"index": 0, "delta": {"content": "", "role": "assistant"}, "finish_reason": "stop", "native_finish_reason": "stop"}] |
| openrouter | baidu/ernie-5.5-flash-preview:free | stream | assembled_text | info | '1 2 3 4 5' |
| openrouter | baidu/ernie-5.5-flash-preview:free | stream | extra_chunk_fields | DIFF | ['provider'] |
| openrouter | baidu/ernie-5.5-flash-preview:free | stream_tools | request_succeeded | n/a | HTTP 429: Provider returned error / tpm_rate_limit_exceeded |
| openrouter | baidu/ernie-5.5-flash-preview:free | tools | tool_call_returned | ok | 1 call(s); content=None |
| openrouter | baidu/ernie-5.5-flash-preview:free | tools | finish_reason_tool_calls | ok | tool_calls |
| openrouter | baidu/ernie-5.5-flash-preview:free | tools | content_null_with_tool_calls | ok | None |
| openrouter | baidu/ernie-5.5-flash-preview:free | tools | call_id_present | ok | call_8ba9822d172040f7a59ea82e |
| openrouter | baidu/ernie-5.5-flash-preview:free | tools | arguments_is_json_string | ok | str |
| openrouter | baidu/ernie-5.5-flash-preview:free | tools | arguments_parse | ok | valid JSON |
| openrouter | baidu/ernie-5.5-flash-preview:free | tools | arguments_values | info | {'city': 'Lagos', 'unit': 'celsius'} |
| openrouter | google/gemma-4-31b-it:free | basic | object | ok | chat.completion |
| openrouter | google/gemma-4-31b-it:free | basic | model_echo | ok | sent 'google/gemma-4-31b-it:free', got 'google/gemma-4-31b-it:free' |
| openrouter | google/gemma-4-31b-it:free | basic | usage_present | ok | ['completion_tokens', 'completion_tokens_details', 'cost', 'cost_details', 'is_byok', 'prompt_tokens', 'prompt_tokens_details', 'total_tokens'] |
| openrouter | google/gemma-4-31b-it:free | basic | usage_total_adds_up | ok | {'prompt_tokens': 21, 'completion_tokens': 1, 'total_tokens': 22, 'cost': 0, 'is_byok': False, 'prompt_tokens_details': {'cached_tokens': 0, 'cache_write_tokens': 0, 'audio_tokens': 0, 'video_tokens': 0}, 'cost_details': {'upstream_inference_cost': 0, 'upstream_inference_prompt_cost': 0, 'upstream_i |
| openrouter | google/gemma-4-31b-it:free | basic | extra_usage_fields | DIFF | ['cost', 'cost_details', 'is_byok'] |
| openrouter | google/gemma-4-31b-it:free | basic | content_answers | info | 'pong' |
| openrouter | google/gemma-4-31b-it:free | basic | extra_top_level_fields | DIFF | ['provider'] |
| openrouter | google/gemma-4-31b-it:free | basic | extra_message_fields | DIFF | ['reasoning'] |
| openrouter | google/gemma-4-31b-it:free | basic | finish_reason_valid | ok | stop |
| openrouter | google/gemma-4-31b-it:free | json_object | request_succeeded | n/a | HTTP 429: Provider returned error / 429 |
| openrouter | google/gemma-4-31b-it:free | json_schema | content_is_json | FAIL | Nairobi is the capital and largest city of Kenya. Known as the "Green City in the Sun," it is a major global hub for business, diplomacy, and culture in East Af |
| openrouter | google/gemma-4-31b-it:free | json_schema | finish_reason | ok | stop |
| openrouter | google/gemma-4-31b-it:free | json_schema__reqparams | request_succeeded | n/a | HTTP 404: No endpoints found that can handle the requested parameters. To learn more about provider routing, visit: https://openrouter.ai/docs/guides/routing/provider-selection / None |
| openrouter | google/gemma-4-31b-it:free | stream | content_type_event_stream | ok | {'Content-Type': 'text/event-stream', 'X-Generation-Id': 'gen-1796030580-Ni4l3dOaqhKRO9fCLTtU'} |
| openrouter | google/gemma-4-31b-it:free | stream | ends_with_DONE | ok | ['[DONE]'] |
| openrouter | google/gemma-4-31b-it:free | stream | chunk_object | ok | {'chat.completion.chunk'} |
| openrouter | google/gemma-4-31b-it:free | stream | finish_reason_once | DIFF | 2 chunks carry finish_reason: ['stop', 'stop'] |
| openrouter | google/gemma-4-31b-it:free | stream | usage_with_include_usage | DIFF | usage chunk choices=[{"index": 0, "delta": {"content": "", "role": "assistant"}, "finish_reason": "stop", "native_finish_reason": "STOP"}] |
| openrouter | google/gemma-4-31b-it:free | stream | assembled_text | info | '1 2 3 4 5' |
| openrouter | google/gemma-4-31b-it:free | stream | extra_chunk_fields | DIFF | ['provider'] |
| openrouter | google/gemma-4-31b-it:free | tools | request_succeeded | n/a | HTTP 429: Provider returned error / 429 |
| openrouter | liquid/lfm-3-1.7b:free | basic | object | ok | chat.completion |
| openrouter | liquid/lfm-3-1.7b:free | basic | model_echo | ok | sent 'liquid/lfm-3-1.7b:free', got 'liquid/lfm-3-1.7b:free' |
| openrouter | liquid/lfm-3-1.7b:free | basic | usage_present | ok | ['completion_tokens', 'completion_tokens_details', 'cost', 'cost_details', 'is_byok', 'prompt_tokens', 'prompt_tokens_details', 'total_tokens'] |
| openrouter | liquid/lfm-3-1.7b:free | basic | usage_total_adds_up | ok | {'prompt_tokens': 35, 'completion_tokens': 52, 'total_tokens': 87, 'cost': 0, 'is_byok': False, 'prompt_tokens_details': {'cached_tokens': 0, 'cache_write_tokens': 0, 'audio_tokens': 0, 'video_tokens': 0}, 'cost_details': {'upstream_inference_cost': 0, 'upstream_inference_prompt_cost': 0, 'upstream_ |
| openrouter | liquid/lfm-3-1.7b:free | basic | extra_usage_fields | DIFF | ['cost', 'cost_details', 'is_byok'] |
| openrouter | liquid/lfm-3-1.7b:free | basic | content_answers | info | 'pong' |
| openrouter | liquid/lfm-3-1.7b:free | basic | reasoning_tokens | info | 49 of 52 completion tokens were reasoning |
| openrouter | liquid/lfm-3-1.7b:free | basic | extra_top_level_fields | DIFF | ['provider'] |
| openrouter | liquid/lfm-3-1.7b:free | basic | extra_message_fields | DIFF | ['reasoning', 'reasoning_details'] |
| openrouter | liquid/lfm-3-1.7b:free | basic | finish_reason_valid | ok | stop |
| openrouter | liquid/lfm-3-1.7b:free | json_object | content_is_json | ok | {   "city": "Nairobi",   "country": "Kenya" } |
| openrouter | liquid/lfm-3-1.7b:free | json_object | finish_reason | ok | stop |
| openrouter | liquid/lfm-3-1.7b:free | json_schema | content_is_json | FAIL |  |
| openrouter | liquid/lfm-3-1.7b:free | json_schema | finish_reason | DIFF | length |
| openrouter | liquid/lfm-3-1.7b:free | json_schema | reasoning_used_all_tokens | FAIL | max_tokens=300, reasoning_tokens=300, content empty |
| openrouter | liquid/lfm-3-1.7b:free | stream | content_type_event_stream | ok | {'Content-Type': 'text/event-stream', 'X-Generation-Id': 'gen-1796030098-FSALYrlW6KZ1TL00bwU9'} |
| openrouter | liquid/lfm-3-1.7b:free | stream | ends_with_DONE | ok | ['[DONE]'] |
| openrouter | liquid/lfm-3-1.7b:free | stream | chunk_object | ok | {'chat.completion.chunk'} |
| openrouter | liquid/lfm-3-1.7b:free | stream | finish_reason_once | DIFF | 2 chunks carry finish_reason: ['stop', 'stop'] |
| openrouter | liquid/lfm-3-1.7b:free | stream | usage_with_include_usage | DIFF | usage chunk choices=[{"index": 0, "delta": {"content": "", "role": "assistant"}, "finish_reason": "stop", "native_finish_reason": "stop"}] |
| openrouter | liquid/lfm-3-1.7b:free | stream | assembled_text | info | '1 2 3 4 5' |
| openrouter | liquid/lfm-3-1.7b:free | stream | extra_chunk_fields | DIFF | ['provider'] |
| openrouter | liquid/lfm-3-1.7b:free | stream_tools | tool_call_deltas | ok | 6 tool_call delta(s) in 52 chunks |
| openrouter | liquid/lfm-3-1.7b:free | stream_tools | deltas_have_index | ok | [0, 0, 0, 0, 0, 0] |
| openrouter | liquid/lfm-3-1.7b:free | stream_tools | first_delta_has_id_and_name | ok | {"index": 0, "id": "call_ba25be1ceee04d2793398786", "type": "function", "function": {"name": "get_weather", "arguments": ""}} |
| openrouter | liquid/lfm-3-1.7b:free | stream_tools | id_sent_once | ok | 1 deltas carry an id, 1 distinct |
| openrouter | liquid/lfm-3-1.7b:free | stream_tools | assembled_arguments_parse | ok | 6 delta(s) -> valid JSON |
| openrouter | liquid/lfm-3-1.7b:free | stream_tools | arguments_values | info | {'city': 'Lagos', 'unit': 'celsius'} |
| openrouter | liquid/lfm-3-1.7b:free | stream_tools | stream_finish_reason | ok | ['tool_calls', 'tool_calls'] |
| openrouter | liquid/lfm-3-1.7b:free | tools | tool_call_returned | ok | 1 call(s); content=None |
| openrouter | liquid/lfm-3-1.7b:free | tools | finish_reason_tool_calls | ok | tool_calls |
| openrouter | liquid/lfm-3-1.7b:free | tools | content_null_with_tool_calls | ok | None |
| openrouter | liquid/lfm-3-1.7b:free | tools | call_id_present | ok | call_44858b901ad64012ae1dcc1a |
| openrouter | liquid/lfm-3-1.7b:free | tools | arguments_is_json_string | ok | str |
| openrouter | liquid/lfm-3-1.7b:free | tools | arguments_parse | ok | valid JSON |
| openrouter | liquid/lfm-3-1.7b:free | tools | arguments_values | info | {'city': 'Lagos', 'unit': 'celsius'} |
| openrouter | nvidia/nemotron-3.5-super-vl:free | basic | object | ok | chat.completion |
| openrouter | nvidia/nemotron-3.5-super-vl:free | basic | model_echo | ok | sent 'nvidia/nemotron-3.5-super-vl:free', got 'nvidia/nemotron-3.5-super-vl:free' |
| openrouter | nvidia/nemotron-3.5-super-vl:free | basic | usage_present | ok | ['completion_tokens', 'completion_tokens_details', 'cost', 'cost_details', 'is_byok', 'prompt_tokens', 'prompt_tokens_details', 'total_tokens'] |
| openrouter | nvidia/nemotron-3.5-super-vl:free | basic | usage_total_adds_up | ok | {'prompt_tokens': 36, 'completion_tokens': 22, 'total_tokens': 58, 'cost': 0, 'is_byok': False, 'prompt_tokens_details': {'cached_tokens': 0, 'cache_write_tokens': 0, 'audio_tokens': 0, 'video_tokens': 0}, 'cost_details': {'upstream_inference_cost': 0, 'upstream_inference_prompt_cost': 0, 'upstream_ |
| openrouter | nvidia/nemotron-3.5-super-vl:free | basic | extra_usage_fields | DIFF | ['cost', 'cost_details', 'is_byok'] |
| openrouter | nvidia/nemotron-3.5-super-vl:free | basic | content_answers | info | 'pong' |
| openrouter | nvidia/nemotron-3.5-super-vl:free | basic | reasoning_tokens | info | 18 of 22 completion tokens were reasoning |
| openrouter | nvidia/nemotron-3.5-super-vl:free | basic | extra_top_level_fields | DIFF | ['provider'] |
| openrouter | nvidia/nemotron-3.5-super-vl:free | basic | extra_message_fields | DIFF | ['reasoning', 'reasoning_details'] |
| openrouter | nvidia/nemotron-3.5-super-vl:free | basic | finish_reason_valid | ok | stop |
| openrouter | nvidia/nemotron-3.5-super-vl:free | json_object | content_is_json | ok | {"city": "Nairobi", "country": "Kenya"} |
| openrouter | nvidia/nemotron-3.5-super-vl:free | json_object | finish_reason | ok | stop |
| openrouter | nvidia/nemotron-3.5-super-vl:free | json_schema | content_is_json | ok | {"city": "Nairobi", "country": "Kenya", "population_millions": 5.3} |
| openrouter | nvidia/nemotron-3.5-super-vl:free | json_schema | matches_strict_schema | ok | {'city': 'Nairobi', 'country': 'Kenya', 'population_millions': 5.3} |
| openrouter | nvidia/nemotron-3.5-super-vl:free | json_schema | finish_reason | ok | stop |
| openrouter | nvidia/nemotron-3.5-super-vl:free | stream | content_type_event_stream | ok | {'Content-Type': 'text/event-stream', 'X-Generation-Id': 'gen-1796029894-R0qfbhIBfP8cyvXhcF5P'} |
| openrouter | nvidia/nemotron-3.5-super-vl:free | stream | ends_with_DONE | ok | ['[DONE]'] |
| openrouter | nvidia/nemotron-3.5-super-vl:free | stream | chunk_object | ok | {'chat.completion.chunk'} |
| openrouter | nvidia/nemotron-3.5-super-vl:free | stream | finish_reason_once | DIFF | 2 chunks carry finish_reason: ['stop', 'stop'] |
| openrouter | nvidia/nemotron-3.5-super-vl:free | stream | usage_with_include_usage | DIFF | usage chunk choices=[{"index": 0, "delta": {"content": "", "role": "assistant"}, "finish_reason": "stop", "native_finish_reason": "stop"}] |
| openrouter | nvidia/nemotron-3.5-super-vl:free | stream | assembled_text | info | '1 2 3 4 5' |
| openrouter | nvidia/nemotron-3.5-super-vl:free | stream | extra_chunk_fields | DIFF | ['provider'] |
| openrouter | nvidia/nemotron-3.5-super-vl:free | stream_tools | tool_call_deltas | ok | 2 tool_call delta(s) in 20 chunks |
| openrouter | nvidia/nemotron-3.5-super-vl:free | stream_tools | deltas_have_index | ok | [0, 0] |
| openrouter | nvidia/nemotron-3.5-super-vl:free | stream_tools | first_delta_has_id_and_name | ok | {"index": 0, "id": "call-48854f73-0fd8-4671-9b53-10f130102880", "type": "function", "function": {"name": "get_weather", "arguments": ""}} |
| openrouter | nvidia/nemotron-3.5-super-vl:free | stream_tools | id_sent_once | ok | 1 deltas carry an id, 1 distinct |
| openrouter | nvidia/nemotron-3.5-super-vl:free | stream_tools | assembled_arguments_parse | ok | 2 delta(s) -> valid JSON |
| openrouter | nvidia/nemotron-3.5-super-vl:free | stream_tools | arguments_values | info | {'city': 'Lagos', 'unit': 'celsius'} |
| openrouter | nvidia/nemotron-3.5-super-vl:free | stream_tools | stream_finish_reason | ok | ['tool_calls', 'tool_calls'] |
| openrouter | nvidia/nemotron-3.5-super-vl:free | tools | tool_call_returned | ok | 1 call(s); content=None |
| openrouter | nvidia/nemotron-3.5-super-vl:free | tools | finish_reason_tool_calls | ok | tool_calls |
| openrouter | nvidia/nemotron-3.5-super-vl:free | tools | content_null_with_tool_calls | ok | None |
| openrouter | nvidia/nemotron-3.5-super-vl:free | tools | call_id_present | ok | call-42ccca7e-0ddb-4290-9f45-7b65a7b336ab |
| openrouter | nvidia/nemotron-3.5-super-vl:free | tools | arguments_is_json_string | ok | str |
| openrouter | nvidia/nemotron-3.5-super-vl:free | tools | arguments_parse | ok | valid JSON |
| openrouter | nvidia/nemotron-3.5-super-vl:free | tools | arguments_values | info | {'city': 'Lagos', 'unit': 'celsius'} |
