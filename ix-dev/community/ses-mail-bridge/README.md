# SES Mail Bridge

[SES Mail Bridge](https://github.com/sth2258/ses-mail-bridge) delivers the mail Amazon SES receives for your domain to a local SMTP server,
such as the SimpleLogin app, so no inbound port 25 has to be open at home.

SES stores each message in S3 and notifies an SQS queue through SNS. The bridge polls the queue, downloads the message and delivers it
with its original envelope. A queue message is only deleted once the SMTP server accepted the mail. See the
[setup guide](https://github.com/sth2258/ses-mail-bridge#readme) for the AWS resources it needs.

The container healthcheck uses the liveness endpoint (/healthz, healthy while the polling loop runs). To check that the AWS credentials and the queue work, query the readiness endpoint (/readyz) on port 8080 inside the container, or watch the logs.
