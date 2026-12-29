function cut_review_spawn()
{
	level endon( "end_game" );
	for ( ;; )
	{
		players = GetPlayers();
		if ( players.size == 1 && IsAlive( players[0] ) )
		{
			players[0] thread cut_tour();
			return;
		}
		wait 0.25;
	}
}

function cut_tour()
{
	level endon( "end_game" );
	self endon( "disconnect" );
	self endon( "death" );
	wait 10;
	start = ( 320, 0, 4 );
	self SetOrigin( start );
	self SetPlayerAngles( ( 0, 0, 0 ) );
	rig = Spawn( "script_origin", start );
	rig.angles = ( 0, 0, 0 );
	self PlayerLinkToAbsolute( rig );
	rig MoveTo( ( 5960, 0, 4 ), 44, 1, 1 );
	wait 2;
	rig RotateTo( ( -61, 12, 0 ), 4, 1, 1 );
	wait 5;
	rig RotateTo( ( -6, 18, 0 ), 4, 1, 1 );
	wait 5;
	rig RotateTo( ( -8, -21, 0 ), 4, 1, 1 );
	wait 4.5;
	rig RotateTo( ( -43, 4, 0 ), 3, 1, 1 );
	wait 4;
	rig RotateTo( ( 1, 0, 0 ), 4, 1, 1 );
	wait 6;
	rig RotateTo( ( -14, 22, 0 ), 4, 1, 1 );
	wait 5;
	rig RotateTo( ( -3, 0, 0 ), 4, 1, 1 );
	wait 10;
	self Unlink();
	rig Delete();
	self SetOrigin( start );
	self SetPlayerAngles( ( 0, 0, 0 ) );
}
