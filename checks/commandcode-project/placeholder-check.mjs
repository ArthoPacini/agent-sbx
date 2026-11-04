// Test-only guard: never display an unexpected environment value.
const value = process.env.COMMAND_CODE_API_KEY;
const expected = process.env.PISB_EXPECTED_CUSTOM_PLACEHOLDER;
if (typeof value !== 'string' || !/^sbx-cs-[A-Za-z0-9_-]{8,}$/.test(value)
    || typeof expected !== 'string' || value !== expected) {
  console.error('CommandCode placeholder verification failed; value deliberately withheld. No model call allowed.');
  process.exit(78);
}
console.log('PISB_COMMANDCODE_PLACEHOLDER_VERIFIED');
