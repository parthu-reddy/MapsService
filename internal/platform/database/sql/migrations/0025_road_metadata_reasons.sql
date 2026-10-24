-- Append editor change reasons without rewriting any historical document.
ALTER TABLE routing.metadata_revisions ADD COLUMN reason text NOT NULL DEFAULT ''
 CHECK(octet_length(reason)<=1024);
