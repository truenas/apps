# Langfuse

[Langfuse](https://langfuse.com) is an open source LLM engineering platform. It provides tracing, prompt management, evaluations and metrics to debug and improve LLM applications.

**S3 storage:** Langfuse needs an external S3 compatible object storage for event, media and export blobs, and this app does not bundle one. Fill in the S3 Provider section with the endpoint, bucket and credentials. Any S3 compatible provider works, and the TrueNAS catalog apps silo-s3 (a MinIO fork) or garage are suggested. Create the bucket first, Langfuse does not create it.

If your browser cannot reach the endpoint the containers use, set Public Endpoint to a URL it can reach, because media uploads and export downloads go directly from the browser to S3.
