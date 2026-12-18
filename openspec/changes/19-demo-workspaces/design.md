# MCX demo workspace coverage

Extend the indigo and champagne experience to My Activity, Contacts, Knowledge
Base, Call Logs and Live Queue. Keep native actions and links and use Studio's
existing portal renderer for the member experience. Keep the Sketch environment
isolated from the MCX database and use synthetic content in prototypes.

The Sketch version is stored in the isolated local Sketch site under
`mcx-service-desk-workspaces`. Its synthetic workspace routes validated the
heading hierarchy and champagne accent. The live agent routes reuse the shared
page frame, while the Studio member app receives the accent through its
existing site-scoped stylesheet. The Sketch site uses a separate database
socket and Redis instances.
