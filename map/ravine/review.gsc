#precache( "model", "cut_figure" );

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

function cut_figure( position )
{
	figure = Spawn( "script_model", position );
	figure SetModel( "cut_figure" );
	return figure;
}

function cut_tour()
{
	level endon( "end_game" );
	self endon( "disconnect" );
	self endon( "death" );
	wait 10;
	start = ( 320, 0, 4 );
	self SetOrigin( start );
	self SetPlayerAngles( ( 2, 0, 0 ) );
	rig = Spawn( "script_origin", start );
	rig.angles = ( 2, 0, 0 );
	self PlayerLinkToAbsolute( rig );
	self cut_set_light( 0 );
	nearFigure = cut_figure( ( 1520, 64, 1 ) );
	middleFigure = cut_figure( ( 1840, -76, 1 ) );
	farFigure = cut_figure( ( 2320, 42, 1 ) );
	rig MoveTo( ( 1280, 0, 4 ), 7, 1, 1 );
	wait 7;
	for ( beam = 0; beam <= 1; beam++ )
	{
		self cut_set_light( beam );
		wait 2;
		rig RotateYaw( 180, 6, 1, 1 );
		wait 9;
		rig RotateYaw( 180, 6, 1, 1 );
		wait 7;
	}
	self cut_set_light( 0 );
	rig RotateTo( ( -54, 8, 0 ), 3, 1, 1 );
	wait 7;
	nearFigure Delete();
	middleFigure Delete();
	farFigure Delete();
	rig MoveTo( ( 2100, 0, 4 ), 9, 1, 1 );
	rig RotateTo( ( -12, -8, 0 ), 5, 1, 1 );
	wait 7;
	rig RotateTo( ( 2, 0, 0 ), 2, 0.5, 0.5 );
	wait 3;
	self Unlink();
	rig Delete();
	self SetOrigin( start );
	self SetPlayerAngles( ( 0, 0, 0 ) );
}
