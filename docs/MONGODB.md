# MIA learning and storage

Use one database per trusted owner and one running brain per database. Web, Android, CLI and MCP clients using that brain share the same memories. A browser reload clears the visible transcript. The server keeps episodes, facts, skills, confirmation tickets, audit events, growth, feedback and mood. Working context stays in RAM.

## Start with MongoDB

Install the optional driver from the repository with `pip install -e ".[mongo]"`. Have your server inject `MIA_MONGODB_URI` from private configuration. Set `MIA_MONGODB_DATABASE` to override the database in the URI (default `mia`). Use a dedicated read/write account for this database and a TLS connection for remote deployments. Keep the URI out of Git, browser scripts and Android packages.

For an existing local test database on loopback, run

```sh
MIA_MONGODB_URI=mongodb://127.0.0.1:27017/mia mia serve
```

Check `/api/status` for `storage` equal to `mongodb`. A connection failure stops startup. Without the URI, MIA uses SQLite. Switching databases does not migrate data. An empty database starts with fresh memories and safety state. Check the emergency stop and device settings before connecting devices. Return to the original database by restoring its configuration.

## Try learning

1. Say “My favorite color is blue”, then “My favorite color is green”. Ask “What is my favorite color?” Only the latest value should be active. Historical values remain stored.
2. Say “Remember that Thursday is project day”. Find the note in Dashboard → Semantic Facts. Notes are stored as text and do not execute device actions.
3. Rate a reply Helpful or Not helpful. Helpful raises the rank of matching episodes. Not helpful excludes the episode from future episodic recall and sleep replay. Ratings do not erase facts, delete existing skills or reverse device actions. You can change your vote in the same view.

This is memory-based learning. It does not update model weights. Recalled facts may be included in prompts to your configured model. Only enter information appropriate for that provider. The private static demo has no connection to this database.

## Tests

Set MIA_TEST_MONGODB_URI to an isolated test server and run `pytest tests/test_learning_storage.py`. The suite creates and drops random mia_test_ databases. Never supply a production URI for tests.
