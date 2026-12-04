# SPDX-License-Identifier: MIT
# Simple English auction

beneficiary: public(address)
auctionEnd: public(uint256)
highestBidder: public(address)
highestBid: public(uint256)
ended: public(bool)

@external
def __init__(_beneficiary: address, _biddingTime: uint256):
    self.beneficiary = _beneficiary
    self.auctionEnd = block.timestamp + _biddingTime

@external
def bid():
    assert block.timestamp <= self.auctionEnd
    assert msg.value > self.highestBid

    if self.highestBid != 0:
        send(self.highestBidder, self.highestBid)

    self.highestBidder = msg.sender
    self.highestBid = msg.value

@external
def withdraw():
    pass # Simplified – not used here