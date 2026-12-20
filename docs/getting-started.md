# Getting started

## Install

=== "Python"

    ```bash
    pip install indic-pii-guard                 # rules only, zero dependencies
    pip install "indic-pii-guard[llm]"          # + AI layer for names and addresses
    pip install "indic-pii-guard[proxy]"        # + drop-in proxy server
    pip install "indic-pii-guard[langchain]"    # + LangChain wrapper
    pip install "indic-pii-guard[llamaindex]"   # + LlamaIndex wrapper
    ```

    Python 3.9 or newer.

=== "JavaScript / TypeScript"

    ```bash
    npm install indic-pii-guard
    ```

    Node 18 or newer. ESM and CommonJS, with TypeScript types.

## First mask

=== "Python"

    ```python
    from indic_pii_guard import PIIGuard

    guard = PIIGuard()
    result = guard.mask("Aadhaar 4914 1777 6311, PAN ABCPE1234F, mobile +91 98765 43210")

    print(result.text)
    # Aadhaar <AADHAAR_1>, PAN <PAN_1>, mobile <PHONE_1>

    print(guard.unmask("Verified <PAN_1>.", result.vault))
    # Verified ABCPE1234F.
    ```

=== "JavaScript / TypeScript"

    ```ts
    import { PIIGuard } from "indic-pii-guard";

    const guard = new PIIGuard();
    const { text, vault } = guard.mask("Aadhaar 4914 1777 6311, PAN ABCPE1234F");
    // 'Aadhaar <AADHAAR_1>, PAN <PAN_1>'

    guard.unmask("Verified <PAN_1>.", vault);
    // 'Verified ABCPE1234F.'
    ```

That's the whole idea: mask before the model call, unmask after. Everything else
in these docs is a more convenient way to do those two steps.

!!! warning "Keep the vault private"
    The vault maps placeholders back to the real values. Keep it in memory for the
    length of a request or conversation. Don't log it or store it unencrypted.
