# Legal notice and privacy information for KlimaCheck

<!-- source-sha256: 8e7febb9cb80c3d1d81d82e79c1baae6221e4bc701ec3f8ad1870fb9d2f86005 -->

As of 19 November 2026.

This translation corresponds to the [German legal notice and privacy information](../de/datenschutz.md).
The German version is authoritative. These notices concern the independently
and personally operated KlimaCheck service for teaching, research and school projects.

## Provider, person responsible for content, and privacy contact

Dr. Christoph Reudenbach

Work contact address: Department of Geography, Philipps-Universität Marburg,
GI-Labor & UAV. The person named above is the provider of this personally
operated service. The affiliation gives the work contact and does not imply
that the institution operates the service.

Deutschhausstraße 10, 35032 Marburg, Germany

Email: reudenbach@geo.uni-marburg.de

## Purpose of the service

KlimaCheck supports teaching, research and school projects, including Jugend
forscht. Participants can design interventions in physical spaces, run
microclimate simulations and compare results.

Account management assigns individuals or groups to shared projects and
teaching profiles. The visit overview helps coordinate support and development
so that ongoing group work is not disrupted inadvertently. The visit history,
limited to 90 days, also gives an indication that a group account was used.
It provides no evidence of the quality or amount of work and is not used for
assessment. This use does not in itself imply an agreement to conduct a separate
research study of usage behaviour.

## Legal basis

Article 6(1)(f) of the GDPR is the intended basis for required access, project
assignment and secure technical operation, including transmission. The
legitimate interests are reliable provision of the requested workspaces,
protection against unauthorised access and support for collaborative modelling.
The [balancing assessment](../de/datenschutz-pruefvermerk.md#rechtsgrundlagen-und-dokumentierte-abwägung)
for these limited operations takes account of group identifiers, restricted
access and the interests of minors. It does not justify keeping visit history
indefinitely.

Section 25(2)(2) of the TDDDG applies to the strictly necessary session cookie.
That cookie does not require separate consent. This does not automatically
apply to all display settings or the visit history stored on the server.
Acknowledging this notice does not authorise arbitrary further use of data.

## Use in schools and by minors

A school or group can use an existing group account with an opaque identifier.
This account requires no personal email address. Technical access data are
still processed, so full anonymity cannot be promised. Project text should
contain no personal information about pupils.

The school remains responsible for its own decision to use the service and
for its legal basis. Use of a personal server operated externally does not
change that responsibility. Where consent is required, its voluntary nature
and any required involvement of parents or legal guardians must be ensured
separately. A checkbox at sign-in does not replace these steps. Processing
on a school's instructions or jointly determined data processing must be
arranged appropriately before use. The [arrangements for school use](../de/datenschutz-pruefvermerk.md#schulen-und-minderjährige-bundeslandübergreifende-einsatzregelung)
explain these roles across German federal states.

## Access and sessions

Accounts are created by the administration. The stored data are the username, a
display name (alias), a hash of the password (not the password itself), the assigned
user template with any deviations, the group, the initial project, the flags
“active”, “observer” or “guest”, a session revision and a permanent, opaque account
identifier. An account can represent a person or a whole group. Keep the password
confidential. There is no self-registration and no collection of email addresses.

For new scenarios and model runs, the private account file additionally stores the
opaque creator identifier, the account display name, creation time and archiving
information. Scenarios have a type and tags for organisation. New work is initially
accessible only to its own account and administrators. The administration manages
sharing explicitly. Individual group members using a shared account are not
distinguished from one another. Previous scenario versions are kept beside the
project as local backups with a checksum. Only the creator and administrators can
access this history.

After sign-in, the browser stores the signed cookie `kc_zugang2`. It contains the
account identifier, session revision and expiry time. The password is excluded.
The cookie lasts no more than 30 days. It is set with Secure, HttpOnly and
SameSite=Lax. An administrator login has a separate cookie, and the admin preview
“view as” uses another one that only works together with a valid administrator login.

**Log out / switch access** removes the KlimaCheck access cookies from this browser,
including the earlier `kc_nutzer` and `kc_zugang` cookies. Other browsers and the
password are unaffected. The session cookies serve access control and are not used
for advertising.

## Visit history and technical logs

Opening or reloading the interface creates a visit entry with a random visit
identifier, the person or group identifier, shared projects, start time and last
contact. The existing profile request updates the last contact. This history
survives server restarts and is visible only in the administration area. The
history itself stores no IP addresses, browser characteristics or individual
editing steps. A last contact does not establish continuous presence.

Separately, the application logs actions and errors such as scenario changes,
case builds and simulation starts. The web server can log technical access
with the IP address, requested URL, HTTP method and response status. Although
the visit history omits IP addresses, other parts of the system can process
them.

## Local browser storage

The interface keeps display options, column layout and project measurement
points, among other settings, in the browser's Local Storage. Signing out or
deleting an account does not remove these entries automatically. Clear the
site data in the browser to remove them. The server continues to check access
to projects. For editorial announcements, closing a message stores only the
ID of the last publication read (`kc_neuigkeit_gelesen`). This ID is never
sent to the server. There are no server-side readership statistics and no
automatic emails. **Announcements** reopens the message in the browser.
Clearing the site data removes the local read marker.

## Cloudflare tunnel

Public access passes through Cloudflare, Inc., 101 Townsend Street,
San Francisco, CA 94107, USA, to the locally operated server. Processing
includes in particular IP addresses, routing data and HTTP request data.

Section 6.1 of the self-service terms incorporates the Data Processing
Addendum (DPA), and section 2.6 also covers free services. Under these
standard terms a separately negotiated individual contract is unnecessary.
The specific account ownership and any special agreements were not inspected.

Processing outside the European Economic Area is possible. Section 6 of the
DPA names the EU-US Data Privacy Framework and the EU Standard Contractual
Clauses for covered restricted transfers. There is no assurance that
processing takes place exclusively in Germany or the EU. These are the
provider's published commitments. Cloudflare's internal processing was
not independently checked.

The provider's privacy policy also addresses its own processing of network
data and retention according to purpose. It establishes no single retention
period for all the services in use. Actual log retention settings were not
inspected. The documents reviewed are linked in the
[assessment note](../de/datenschutz-pruefvermerk.md#cloudflare-konkret-geklärte-vertragslage).

## Closing an account and retention of project data

The administration removes an account, at the user's request or on its own initiative.
This removes only its entry from the account file; the next request rejects existing
sessions for that account. For group accounts, this applies to the whole group.
Other accounts remain available.

In the private creator register, the displayed account name is replaced with
“Former account”. The opaque provenance identifier remains to associate the
retained work. Names that someone entered manually in project text are not
removed. Such details should be kept out of these texts.

**Projects, scenarios and simulation results are retained.** Running
simulations continue. Project data are intended to be preserved as open
technical work. Removing an account does not revoke the open licences
applicable to those data or publish data that had not been published.
Rights to third-party data are unaffected. Avoid confidential or personal
details in project text where they are unnecessary for the work.

Removing an account does not remove visit history or technical logs. Each visit
entry is removed independently after 90 days from its last contact. Cleanup
occurs at the next profile request or when the administration overview next
opens, including after a server restart. A separate timed deletion service
does not run in the absence of these requests. Retention of technical
server logs must be determined separately. Removing an account does not
replace exercising privacy rights with the controller.

## Rights and complaints

You can contact the controller named above to request access, rectification,
erasure or restriction of processing, or to object. Rights in a specific case
depend on the relevant legal basis and statutory requirements. In particular,
Article 21 of the GDPR allows you to object to processing based on legitimate
interests on grounds relating to your particular situation. Any consent
separately given to an additional study can be withdrawn for the future.

You can direct complaints to the Hessian Commissioner for Data Protection
and Freedom of Information, Wilhelmstraße 7, 65185 Wiesbaden.
Email: poststelle@datenschutz.hessen.de.

## Acknowledgement at sign-in

At your first sign-in with a username and password, you
acknowledge that you have read this notice. Only the date and version of
the notice (a page checksum) are stored with your account for this purpose,
so the service need not ask at every sign-in. When the notice changes,
KlimaCheck asks again once. This acknowledgement confers no blanket consent
or waiver of privacy rights. It does not replace any required approval by
a school or involvement of parents or legal guardians.

## Licences

The KlimaCheck source code is licensed under AGPL-3.0-or-later and the
documentation under CC BY 4.0. Project data and third-party data are subject
to their respective licences. An open licence does not automatically permit
publication of personal data.
