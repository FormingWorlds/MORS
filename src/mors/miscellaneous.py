
"""Module for holding miscellaneous functions that can be used by many other modules."""

# Imports for standard stuff needed here
import inspect
import sys
import numpy as np
import pickle
import pathlib

# Imports for mors modules
import mors.constants as const

def _GetPackageDirectory():
    """Gets path to main directory where the code is installed."""

    return str(pathlib.Path(__file__).parent.absolute())+"/data/"

def _convertFloatArray(Xin):
    """Takes a value and returns either as float or numpy.ndarray of floats."""

    # If input is float or int, return float version
    if isinstance(Xin,(float,int)):
        return float(Xin)

    # If input is a list, numpy array version (will only work if elements can be converted into floats)
    if isinstance(Xin,list):
        X = np.zeros(len(Xin))
        for i in range(0,len(Xin)):
            X[i] = float(Xin[i])
        return X

    # If input is a numpy object then do stuff
    if ( type(Xin).__module__ == 'numpy' ):

        # First see if it can be converted into a float (i.e. a 1-element array)
        isNumber = True
        try:
            X = float(Xin)
        except:
            isNumber = False

        # If it is just a single value, return float version
        if ( isNumber ):
            return float(X)

        # Otherwise, turn it into an array
        X = np.zeros(len(Xin))
        for i in range(0,len(Xin)):
            X[i] = float(Xin[i])
        return X

    return

def Load(filename):
    """Takes filename of saved star or cluster and loads object."""

    # Load the object
    with open(filename,'rb') as f:
        obj = pickle.load(f)

    # Setup the quantity functions (which for some reason do not work on objects loaded from pickle)
    obj._setupQuantityFunctions()

    return obj

def ModelCluster():
    """Reads the model cluster used in Johnstone et al. (2020)."""

    # Get directory where package is installed
    packageDir = _GetPackageDirectory()

    # Set filename including path
    filename = packageDir + "ModelDistribution.dat"

    # Read lines of file
    with open(filename) as f:
        content = f.readlines()

    # Set number of header lines
    nHeader = 1

    # Get number of steps in file
    nStars = len(content) - nHeader

    # Make arrays
    Mstar = np.zeros(nStars)
    Omega = np.zeros(nStars)

    # Loop over lines and fill arrays
    iStar = 0
    for line in content[nHeader:len(content)]:
        data = line.split()
        Mstar[iStar] = data[0]
        Omega[iStar] = data[1]
        iStar += 1

    return Mstar , Omega

def ActivityLifetime(Age=None,Track=None,Threshold=None,AgeMax=None):
    """
    Takes evolutionary track for parameter, calculates when value drops below threshold.

    This function can be used to determine when a star's emission crosses a given threshold value for a few
    activity quantities. These are Lx, Fx, Rx, and FxHZ for X-rays, and similar values for EUV1, EUV2, EUV,
    XUV, and Ly-alpha. If the star crosses the threshold (from above it to below it) multiple times, this
    will find the final time it will cross the threshold. If the user wants to set a maximum age so that the
    code only looks for crossings of the threshold below this age then this can be done using the AgeMax
    keyword argument. If the track is always below this threshold value then the function returns 0.0.

    Parameters
    ----------
    Age : numpy.ndarray
        Age array for evolutionary track.
    Track : numpy.ndarray
        Value array for evolutionary track.
    Threshold : float
        Value for threshold in units of quantity.
    AgeMax : float , optional
        End age of track to consider in Myr.

    Returns
    ----------
    AgeActive : float
        Activity lifetime in Myr.

    """

    # Make sure parameters set
    if Age is None:
        raise Exception("required argument Age not set")
    if Track is None:
        raise Exception("required argument Track not set")
    if Threshold is None:
        raise Exception("required argument Threshold not set")

    # Make sure Age and Track same length
    if not ( len(Age) == len(Track) ):
        raise Exception("Age and Track are different lengths")

    # Change Age and Track to only be ages below AgeMax, if AgeMax is set
    if not AgeMax is None:
        includeAges = np.where( Age <= AgeMax )
        Age = Age[includeAges]
        Track = Track[includeAges]

    # See if final value below threshold, otherwise return final age
    if ( Track[-1] > Threshold ):
        return Age[-1]

    # Start at end of array and loop backwards
    for iAge in range(len(Age)-1,0,-1):

        # Make sure next one back is not equal to threshold
        if ( Track[iAge-1] == Threshold ):
            return Age[iAge-1]

        # Check if this age bin is when it drops past the threshold
        if ( ( Track[iAge] < Threshold ) and ( Track[iAge-1] > Threshold ) ):

            # Do interpoaltion to get when it crosses
            # Assume here Age = m*Track + c
            mInterp = ( Age[iAge] - Age[iAge-1] ) / ( Track[iAge] - Track[iAge-1] )
            cInterp = Age[iAge] - mInterp * Track[iAge]
            return mInterp*Threshold + cInterp

    return 0.0

def IntegrateEmission(AgeMin=None,AgeMax=None,Age=None,Luminosity=None,aOrb=None):
    """Integrate a piecewise linear luminosity track over an age interval.

    Parameters
    ----------
    AgeMin, AgeMax : float
        Finite lower and upper ages in Myr within the track, in that order.
    Age : array_like
        Strictly increasing sample ages in Myr.
    Luminosity : array_like
        Luminosity in erg/s at each sample age.
    aOrb : float, optional
        Positive orbital distance in AU for a fluence calculation.

    Returns
    -------
    float
        Energy in erg or, with aOrb, fluence in erg/cm². Equal ages give zero.
    """

    # Make sure parameters set
    if AgeMin is None:
        raise Exception("required argument AgeMin not set")
    if AgeMax is None:
        raise Exception("required argument AgeMax not set")
    if Age is None:
        raise Exception("required argument Age not set")
    if Luminosity is None:
        raise Exception("required argument Luminosity not set")

    ages = np.asarray(Age, dtype=float)
    light = np.asarray(Luminosity, dtype=float)
    if ages.ndim != 1 or ages.shape != light.shape or not ages.size:
        raise ValueError('Age and Luminosity are different lengths or invalid vectors')
    if not np.all(np.isfinite(ages)) or np.any(np.diff(ages) <= 0):
        raise ValueError('Age must contain finite, strictly increasing samples')
    if not np.all(np.isfinite(light)):
        raise ValueError('Luminosity must contain finite samples')
    if not ages[0] <= AgeMin <= ages[-1]:
        raise ValueError('AgeMin not in range of evolutionary track')
    if not ages[0] <= AgeMax <= ages[-1]:
        raise ValueError('AgeMax not in range of evolutionary track')
    if AgeMax < AgeMin:
        raise ValueError('AgeMax must be at least AgeMin')
    if aOrb is not None and (not np.isfinite(aOrb) or aOrb <= 0):
        raise ValueError('aOrb must be finite and positive')
    if AgeMin == AgeMax:
        return 0.0

    inside = (ages > AgeMin) & (ages < AgeMax)
    times = np.concatenate(([AgeMin], ages[inside], [AgeMax]))
    values = np.interp(times, ages, light)
    energy = np.trapezoid(values, times) * const.Myr
    if aOrb is not None:
        energy /= 4.0 * const.Pi * (aOrb * const.AU) ** 2
    return float(energy)


def _getIndexLTordered(Xarray,X):
    """Takes min to max ordered array of values and a value, returns index of closest element in array smaller than value."""

    # It is assumed that X is between the min and max of Xarray and it is assumed
    # that Xarray is in ascending order

    # Initial guesses for i
    i1 = 0
    i2 = len(Xarray)-1

    # Check if right value
    if ( Xarray[i1] == X ):
        return i1
    if ( Xarray[i2] == X ):
        return i2

    # Start iterating
    for iIter in range(0,len(Xarray)):

        # Get iMid
        iMid = int(0.5*(i1+i2))

        # Check if iMid is right value
        if ( ( Xarray[iMid] <= X ) and ( Xarray[iMid+1] > X ) ):
            return iMid

        # Work out if answer is between i1 and iMid or iMid and i2
        if ( Xarray[iMid] > X ):
            i2 = iMid
        else:
            i1 = iMid

    # It should not get here
    raise Exception("did not find index")

    return iMid

def _getIndexLT(Xarray,X):
    """Takes array of values and a value, returns index of closest element in array smaller than value."""

    # It is assumed that X is greater than the min of Xarray, but check this
    if ( X < np.min(Xarray) ):
        raise Exception("X is less than minimum of Xarray")

    # Get smaller value by taking difference of X and all Xarray elements
    # then removing all values smaller than 0.0 (i.e. those larger than X)
    deltaX = X - Xarray
    deltaX[np.where(deltaX<0.0)] = np.max(deltaX)*1.1+0.1

    # Get index
    index = np.argmin(deltaX)

    return index

def _getIndexGT(Xarray,X):
    """Takes array of values and a value, returns index of closest element in array larger than value."""

    # It is assumed that X is less than the max of Xarray, but check this
    if ( X > np.max(Xarray) ):
        raise Exception("X is more than maximum of Xarray")

    # Get smaller value by taking difference of X and all Xarray elements
    # then removing all values smaller than 0.0 (i.e. those larger than X)
    deltaX = Xarray - X
    deltaX[np.where(deltaX<0.0)] = np.max(deltaX)*1.1+0.1

    # Get index
    index = np.argmin(deltaX)

    return index
