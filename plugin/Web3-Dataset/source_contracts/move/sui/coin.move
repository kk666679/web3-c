module halal_coin::halal_coin {
    use sui::coin::{Self, Coin, TreasuryCap};
    use sui::transfer;
    use sui::tx_context::{Self, TxContext};

    struct HALAL_COIN has drop {}

    public fun init(witness: HALAL_COIN, ctx: &mut TxContext) {
        let (treasury, metadata) = coin::create_coin(
            witness, 6, b"HALAL", b"HalalCoin", b"Shariah-compliant", option::none(), ctx
        );
        transfer::public_freeze_object(metadata);
        transfer::public_transfer(treasury, tx_context::sender(ctx));
    }

    public fun mint(
        treasury: &mut TreasuryCap<HALAL_COIN>,
        amount: u64,
        recipient: address,
        ctx: &mut TxContext
    ) {
        let coin = coin::mint(treasury, amount, ctx);
        transfer::public_transfer(coin, recipient);
    }
}