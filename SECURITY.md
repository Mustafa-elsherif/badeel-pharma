# Security

Report a problem privately through **Security → Report a vulnerability** on this repository. Please do not
open a public issue. You will hear back within a week. A wrong match between two medicines is urgent too, but
is not a secret: use the public form so that others see it.

What is in place:

* **Nothing leaves the phone.** The page has no server, no account, no cookies and no analytics. Its content
  policy allows only its own files, so even a bug could not send a search anywhere else. The chosen language
  is the only thing it remembers.
* **Downloads.** The list comes over HTTPS from one fixed commit and is refused unless its SHA-256 matches.
  Nothing downloaded is executed.
* **Text is text.** Names from the list are put on the page as text and never as markup.
* **The assistant server** speaks over standard input and output only and opens no port. Its three tools only
  read, limit how much they take in and give back, and never name an alternative to a cancer, transplant or
  biological medicine, whatever the assistant asks for.
* **Supply chain.** Two runtime dependencies, and one more for the assistant server. Workflow actions are
  pinned to commits, tokens are read-only except where a release attaches files, and dependencies are scanned
  weekly.
