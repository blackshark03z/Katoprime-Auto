# PIN Error State – Antigravity Ready

## Page

- Actual URL: `https://fx.katoprimes.com/register/confirm/297527/`
- URL pattern: `https://fx.katoprimes.com/register/confirm/{rid}/`
- Form: `step2`
- Form selector: `[name="step2"]`
- Purpose: email PIN confirmation after successful register submit.

## Key fields

| Role | Selector | Name | Type | Required | Note |
|---|---|---|---|---|---|
| Email PIN | `#step2_pin` | `step2[pin]` | text | true | Fill with PIN read from email. Do not hardcode. |
| CSRF token | `#step2__token` | `step2[_token]` | hidden | false | Keep server-generated value. Do not hardcode. |

## Actions

- Submit button: `form[name="step2"] button[type="submit"]`
- Button text: `Continue`
- Back link: returns to `/register/?rid={rid}`
- Resend PIN button hint: `.j-resend-pin`
- Detected resend text in this dump: `Resend PIN (22)`

## Error state detected

- Main visible error: `Pin is not valid`

Meaning: the PIN submitted was rejected. The bot should not keep retrying the same PIN.

## Recommended bot logic

```js
async function submitEmailPin(page, pin, maxRetries = 3) {
  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    await page.waitForSelector('#step2_pin', { state: 'visible' });
    await page.fill('#step2_pin', '');
    await page.fill('#step2_pin', pin);

    await Promise.allSettled([
      page.waitForNavigation({ waitUntil: 'domcontentloaded', timeout: 10000 }),
      page.click('form[name="step2"] button[type="submit"]')
    ]);

    const bodyText = await page.locator('body').innerText().catch(() => '');

    if (/Pin is not valid/i.test(bodyText)) {
      return {
        ok: false,
        reason: 'PIN_INVALID',
        message: 'Pin is not valid',
        retryable: true
      };
    }

    if (!/\/register\/confirm\//.test(page.url())) {
      return {
        ok: true,
        reason: 'PIN_ACCEPTED',
        url: page.url()
      };
    }
  }

  return {
    ok: false,
    reason: 'MAX_RETRY_REACHED'
  };
}
```

## Antigravity instructions

Use this state as `04_pin_error`.

Rules:

1. Ignore the dump panel elements:
   - `#__ai_dump_panel__`
   - `#__ai_dump_name__`
   - `#dump_json`
   - `#dump_html`
   - `#dump_both`
   - `#copy_json`
   - `#close_dump`
2. Never hardcode `step2[_token]`.
3. Never hardcode the PIN value from dump. It was intentionally wrong.
4. When error text `Pin is not valid` appears, classify the attempt as PIN invalid.
5. Retry only after receiving a new PIN from email/server.
6. Do not click Resend PIN while countdown is still visible or the button is disabled.
