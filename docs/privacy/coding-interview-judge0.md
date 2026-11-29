# Privacy wording: coding interviews with a hosted code-execution provider (draft)

**Status:** draft for approval. Nothing is shown in the app yet, and M7 is not implemented.

**Context:**
- Klyro's coding interview (M7) runs candidate code on **hosted Judge0**, a third-party code-execution service, behind a provider interface.
- The code itself, the chosen language and the test inputs leave Klyro's infrastructure.
- Klyro does not currently have a privacy policy page. The full-policy text below can go into one when it's created.

Fill in the bracketed items once the provider and contract are chosen. They depend on that provider's terms and must not be guessed.

---

## 1. Notice shown before a coding interview starts (in the product)

> **How your code is run**
> To run and test your code, Klyro sends it to **[Provider name]**, a third-party code-execution service. What we send: your code, the programming language, and the test inputs for this problem. We do **not** send your name, email address, resume or any other account details.
> [Provider name] runs the code in an isolated sandbox and returns the output to Klyro. They keep submissions for **[retention period, e.g. up to N days]** under their own terms ([link to provider privacy policy]).
> Please don't include personal information (such as names, emails, passwords or API keys) in your code.
>
> ☐ I understand that my code will be processed by [Provider name] to run my coding interview.
>
> [Start coding interview]  ·  [Not now]

The coding interview cannot start until the box is ticked. Klyro records the consent time and the notice version. Voice and standard interviews are unaffected.

## 2. Short line next to the "Run" / "Submit" buttons

> Code runs on [Provider name]'s secure sandbox. Don't include personal data or secrets.

## 3. Section for Klyro's privacy policy

> **Coding interviews and code execution**
> When you take a coding interview, the code you write, the programming language you select and the problem's test inputs are sent to **[Provider legal name]** ("the code-execution provider"), located in **[country/region]**, so that your code can be compiled and run in an isolated environment and the results returned to Klyro.
>
> - **What is shared:** source code, programming language, test inputs, and technical limits (time and memory). Account details such as your name, email address and resume are not shared.
> - **Purpose:** running and testing your code to produce your coding-interview results. The provider acts as **[a processor / service provider]** for this purpose.
> - **Retention:** the provider retains submissions for **[period]** under **[link to provider terms]**. Klyro stores your code and results with your interview so you can review them, and deletes them when you delete that interview from your history.
> - **International transfer:** **[describe safeguards if the provider is outside the user's region, e.g. Standard Contractual Clauses]**.
> - **Your choices:** coding interviews are optional. You can delete coding interviews from your history at any time.

## 4. Engineering commitments behind this wording (to be implemented in M7)

- Submissions send only code, language, stdin/test inputs and limits. No user ID, email or name in any field, header or callback URL.
- Hidden test cases stay server-side; only the provider receives them, for execution.
- No Klyro secrets are ever placed in the sandbox environment.
- Consent is stored per user with a notice version. A wording change requires consent again.
- Deleting an interview deletes the stored code, because the code is kept on the interview record. The provider's own copy follows its retention period, which is why the wording states it.
- Klyro has no account-deletion feature yet, so the wording must not promise one. If account deletion is added later, it must also delete stored code, and the wording can then mention it (a wording change requires consent again).
