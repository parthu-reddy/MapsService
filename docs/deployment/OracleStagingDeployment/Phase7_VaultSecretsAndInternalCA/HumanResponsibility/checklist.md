# Phase 7 human checklist

- [x] Vault and key — provided: Standard (`DEFAULT`) Vault and software-protected AES-256 key in `ramky1107 (root)`.
      Vault OCID `ocid1.vault.oc1.ap-hyderabad-1.gfvq7gqvaaeik.abuhsljrgeacigrxxjacigaosmy6dfynzqwpbyearc6phpzwqftdjnfgt33a`;
      key OCID `ocid1.key.oc1.ap-hyderabad-1.gfvq7gqvaaeik.abuhsljr2xxt6q2qq44ooiij3ssof6edw7ahxikdhfmrf3so6mymeqpsfpva`.
- [x] Dynamic group and policy — provided: `maps-vm-dg` matches only instance
      `ocid1.instance.oc1.ap-hyderabad-1.anuhsljrii36e4ac63ewkwmv5bcwruujtg6dhj2vbirfdlegwlxjhcc5vvga`;
      `maps-vault-secret-policy` grants `manage secret-family`, `use vaults`, and `use keys` in the tenancy.
      VM OCI CLI 3.97.1 is installed system-wide; the user verified an instance-principal secret listing exited 0.
- [x] Vault OCID and compartment OCID given in chat — provided; root compartment OCID
      `ocid1.tenancy.oc1..aaaaaaaardjeyj3v5uyrb5d64554sjcixspshzxu7wc5bdmj3e6zdjj4h5eq`.
