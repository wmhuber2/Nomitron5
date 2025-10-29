
Player Commands;
    !challenge @player    : Challenge a player to a fight
    !accept               : Accept the challenge
        (reply to a !challenge)

    !grantBoon @player   : Champion upgrade a player's dice up a step (ex d6 -> d8)
    !grantBane @player   : Champion downgrade a player's dice down a step (ex d6 -> d4)

    !fame                : view your fame

    !dance            :  Make Nomi Dance

    !r #NUM           :  Display rule #NUM
    !rule #NUM        

    !f PHRASE         : Return rules that contain PHRASE
    !find PHRASE
    !search PHRASE

    !roll NdM         : roll N number of dice with M sides ex. !roll 3d69
    !PHRASE ?         : If a phrase ends with a ? and starts with a !, respond like a Magic 8 Ball 
                        (positive, neutral and neg outcome choices all equally likely)

Mod Commands:
    !SET @PLAYER @ROLE LIST OF KEYS = $VALUE   : set for all the mentioned roles or players the keys (which may be in quotes) 
    !DELETE @PLAYER @ROLE LIST OF KEYS         : delete the keyeditem for all mentions

    ex: !SET @Champion @Crorem "Types of Food" Beans = Butch's Baked Beans

    !sudo             :  Add Mod Role
    !sudont           :  Removes Mod Role

    !togglePermInactive @PLAYER : Toggle nomitrons internal inactivity tracker to Active or inactive

    !echo             :  Make nomitron say the following text back

    !clear            :  Clear Current Channel
    !clearAll         :  Reset Bot Completeley (Blocked)

    !restart          :  Restart Bot

    !popProposal      :  Put top 3 proposal on Queue in Voting
    !setProposalNumber $num     :  Set proposal Number to $num
    !enableVoting     :  Enable voting 
    !removeProposal $player
                      :  Remove $player's propsal from Queue

    !extendTurn       :  Extend current turn by 1 week
    !reduceTurn       :  Reduce current turn by  1 week
    !tickTurn         :  Start next turn
