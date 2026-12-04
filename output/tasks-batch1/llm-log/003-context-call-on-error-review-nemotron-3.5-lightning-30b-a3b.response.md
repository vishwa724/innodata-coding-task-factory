{
  "fair": false,
  "unspecified_assertions": [
    "test_lifo_order_and_before_close_callbacks: asserts that close callbacks run in LIFO order (close2 before close1), which is not stated in the instruction"
  ],
  "notes": "The instruction defines error callback LIFO ordering and that they run before close callbacks, but does not specify the relative order of call_on_close callbacks themselves."
}