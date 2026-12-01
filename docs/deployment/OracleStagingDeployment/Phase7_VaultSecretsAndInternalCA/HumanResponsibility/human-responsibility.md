# Phase 7 — human responsibility

## H7a — OCI Vault in the Maps account (console only)

Follow the same one-time steps as `Food Delivery.nosync/Deployment/OracleDeployment/fetch_secrets_from_vault.sh`, in
the **Maps** tenancy:

1. Create a Vault with a master encryption key.
2. Create a dynamic group matching the Maps instance: `ANY {instance.id = '<the Maps instance OCID>'}`.
3. Add a policy in the vault's compartment: `Allow dynamic-group <name> to read secret-family in compartment <c>`
   (`secret-family`, not `secrets`; the latter lists names but cannot read values).
4. Tell the agent the Vault OCID and compartment OCID (OCIDs are identifiers, not credentials). The agent creates the
   secret values itself from the VM through the instance principal, if the policy also allows `manage secret-family`.
   Otherwise it gives you the exact list of secret names to create.

- **Blocks:** Phase 7 and everything after it.
