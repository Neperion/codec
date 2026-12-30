# Security

codec reads files that come from strangers, so these are security problems:

- a file that makes it panic, read or write outside its memory, or never
  come back (in a build with checks or without),
- a file that makes it take more memory than its `Limits` allow.

Please report them privately through GitHub's
[private vulnerability reporting](https://github.com/Neperion/codec/security/advisories/new)
rather than in a public issue, with the file if you can. You'll get an
answer within a week.

A picture or sound that comes out wrong is a bug for a public issue.

Only the latest version is supported.
